#!/usr/bin/env python3
"""Validate the saved MiniMax audition and export SRT plus paragraph timing."""

import argparse
import json
from pathlib import Path
import subprocess

from minimax_tts import AuditionError, read_json, write_json


def normalize(text):
    return "".join(text.split())


def srt_clock(seconds):
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3600000)
    minutes, milliseconds = divmod(milliseconds, 60000)
    seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


def make_cues(raw, duration):
    cues = []
    previous_end = 0.0
    for item in raw:
        # This format was checked against the actual 2026-11-27 API response.
        start = float(item["time_begin"]) / 1000
        end = float(item["time_end"]) / 1000
        if not 0 <= start < end <= duration + 0.1:
            raise AuditionError("字幕时刻超出音频范围；停止导出，不猜测时间单位。")
        if start < previous_end - 0.001:
            raise AuditionError("字幕重叠或顺序不正确。")
        if not item["text"].strip():
            raise AuditionError("字幕为空。")
        cues.append({"start": start, "end": end, "text": item["text"]})
        previous_end = end
    if not cues:
        raise AuditionError("没有字幕。")
    return cues


def align_segments(spec, cues, duration):
    segments = []
    cursor = 0
    for segment in spec["segments"]:
        target = normalize(segment["text"])
        matched = ""
        selected = []
        while matched != target and cursor < len(cues):
            cue = cues[cursor]
            matched += normalize(cue["text"])
            if not target.startswith(matched):
                raise AuditionError(f"字幕与段落 {segment['id']} 不一致，需人工检查。")
            selected.append(cue)
            cursor += 1
        if not selected or matched != target:
            raise AuditionError(f"段落 {segment['id']} 没有完整字幕。")
        segments.append({
            "id": segment["id"],
            "speech_start": selected[0]["start"],
            "speech_end": selected[-1]["end"],
            "text": segment["text"],
            "visual": segment["visual"],
            "cue_count": len(selected),
        })
    if cursor != len(cues):
        raise AuditionError("有未归属的字幕。")
    for index, segment in enumerate(segments):
        next_start = segments[index + 1]["speech_start"] if index + 1 < len(segments) else duration
        segment["hold_until"] = next_start
        segment["pause_after_seconds"] = round(next_start - segment["speech_end"], 6)
    return segments


def render_srt(cues):
    return "\n\n".join(
        f"{index}\n{srt_clock(cue['start'])} --> {srt_clock(cue['end'])}\n{cue['text']}"
        for index, cue in enumerate(cues, start=1)
    ) + "\n"


def prepare(directory):
    directory = Path(directory).resolve()
    manifest = read_json(directory / "manifest.json")
    spec = read_json(directory / "storyboard.json")
    raw = read_json(directory / "subtitles.raw.json")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json",
         str(directory / "audio.mp3")],
        check=True, capture_output=True, text=True,
    )
    duration = float(json.loads(probe.stdout)["format"]["duration"])
    reported_duration = float(manifest["extra_info"]["audio_length"])
    if abs(reported_duration / 1000 - duration) > 0.1:
        raise AuditionError("API 时长与实际音频不匹配；需重新检查时间单位。")
    cues = make_cues(raw, duration)
    segments = align_segments(spec, cues, duration)
    timeline = {
        "audio": "audio.mp3",
        "duration_seconds": duration,
        "time_unit": "seconds",
        "raw_time_unit": "milliseconds; checked against ffprobe and API audio_length",
        "alignment": "exact text concatenation at sentence/paragraph level",
        "note": (
            "既有停顿已包含在音频中，不要再次插入 pause_after。"
            "动作仅定位到段落起止；段落内部的逐词触发尚未实现。"
        ),
        "segments": segments,
        "cues": cues,
    }
    write_json(directory / "timeline.json", timeline)
    (directory / "subtitles.srt").write_text(render_srt(cues), encoding="utf-8")
    print(f"音频：{duration:.3f} 秒；字幕：{len(cues)} 条；画面段落：{len(segments)} 个。")
    for segment in segments:
        print(
            f"{segment['speech_start']:6.2f}–{segment['speech_end']:6.2f}s  "
            f"{segment['id']}"
        )
    print(f"已保存：{directory / 'subtitles.srt'}")
    print(f"已保存：{directory / 'timeline.json'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="包含 audio.mp3 和原始字幕的输出目录")
    args = parser.parse_args()
    try:
        prepare(args.directory)
    except (AuditionError, ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"时间线导出失败：{error}\n")


if __name__ == "__main__":
    main()
