"""Conform the two cached diction pickups to the 10:37.625 master. Offline only."""

import argparse
from fractions import Fraction
import hashlib
from pathlib import Path
import tempfile
import wave

import av
import numpy as np

from finish_pickup import FLAGS
from minimax_tts import build_request, fingerprint, read_json, write_json
from polish_review import (Cue, FPS, HERE, RATE, SR, bcc, burn, decode, ff, srt,
                           streams, verify_burn, wav)
from prepare_timing import make_cues, render_srt


BASE = HERE / "output/pickup-review-v1"
TOTAL = 15303
SOURCE_HASHES = {
    "全文旁白.wav": "9234c95758ebe7310c56b432736a24fb5407df4068fc37fd79a0a776004aae5b",
    "zh-Hans.srt": "90ad0bbc4a40dda0506828822ed0dc1c3f30ee09e93c0b27a8a1a2edec949f67",
    "净画面.mp4": "b0432715a8e2d0abc4bc85416ba5b5b22eda613c2a912abd8ba21a56c9a849b8",
}
# Starts are measured inside quiet gaps on the old WAV. The short lines use
# audible phrase onsets on the new take (the provider returned one long cue).
TAKES = {
    "06": (240350, "01b7d22633a04e4c8be2b71247255932de363aa7027d5a7a0df43da241d52c71",
           (FLAGS[0][0],), [(100, 4242, "这样的交叉有几对，这个排列的长度就是几。")]),
    "10": (507970, "de6447369be9933f8bf0ac3ab4e85220b79a15b1a0b5f9d932380d4d074b0968",
           tuple(row[0] for row in FLAGS[1:]), [
               (120, 3600, "竖线右边填一，横线下边填一。"),
               (4180, 5940, "两排还是从小到大。"),
               (6490, 9710, "右下角有几个点，配对和就是几。")]),
}
GOP = (11998, 12498)
REEL = ((236.5, 248), (505.5, 521))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_take(ch):
    spec = read_json(HERE / "pickups" / f"ch{ch}.json")
    req = build_request(spec)
    key = fingerprint(req)
    folder = HERE / "output" / spec["id"] / key
    manifest = read_json(folder / "manifest.json")
    info = manifest["extra_info"]
    text = "".join(line[2] for line in TAKES[ch][3])
    voice = folder / "audio.mp3"
    data = decode(voice)
    cues = make_cues(read_json(folder / "subtitles.raw.json"), len(data) / SR)
    if (sha(voice) != TAKES[ch][1] or read_json(folder / "request.json") != req or
        manifest["fingerprint"] != key or info["audio_sample_rate"] != SR or
        info["audio_channel"] != 1 or req["text"] != text or "".join(c["text"] for c in cues) != text):
        raise ValueError(f"第 {ch} 节实录与定稿不符")
    return data, int(info["usage_characters"])


def splice(source, cues):
    master, result, edits = source.copy(), list(cues), []
    fade = SR * 8 // 1000
    edge = np.linspace(0, 1, fade)
    for ch, (at, audio_hash, old, lines) in TAKES.items():
        voice, units = load_take(ch)
        a = at * SR // 1000
        b = a + len(voice)
        for i in (a, b):
            if np.abs(source[i-fade:i+fade].astype(int)).max() > 64:
                raise ValueError(f"第 {ch} 节原声剪点不在静音区")
        if max(abs(voice[:fade].astype(int)).max(), abs(voice[-fade:].astype(int)).max()) > 32:
            raise ValueError("补录开头或末尾不是静音")
        master[a:b] = voice
        for i, gain in ((a, edge), (b-fade, edge[::-1])):
            sl = slice(i, i+fade)
            master[sl] = np.rint(source[sl]*(1-gain) + master[sl]*gain)
        idx, = (i for i, c in enumerate(result) if c.text == old[0])
        if tuple(c.text for c in result[idx:idx+len(old)]) != old:
            raise ValueError("旧字幕未连续匹配，拒绝替换")
        result[idx:idx+len(old)] = [Cue(at+s, at+e, text) for s, e, text in lines]
        edits.append(dict(chapter=ch, start_sample=a, end_sample=b, audio_sha256=audio_hash,
                          usage_characters=units, decoded_seconds=len(voice)/SR))
    if len(result) != 186 or any(a.end > b.start for a, b in zip(result, result[1:])):
        raise ValueError("补录字幕数量或时码不正确")
    return master, result, edits


def frame_map():
    # Move the horizontal rule forward 9 frames and the SE highlight back
    # 26 frames. All repeated/skipped frames fall on static holds.
    old = np.array([GOP[0], 12219, 12240, 12267, 12285, 12312, 12342, 12408, GOP[1]-1])
    new = old + [0, 0, -9, -9, 0, 26, 26, 0, 0]
    return np.rint(np.interp(np.arange(*GOP), new, old)).astype(int) - GOP[0]


def picture(temp, audio, clean):
    src = BASE / "净画面.mp4"
    ff("-i", src, "-map", "0:v:0", "-c:v", "copy", "-f", "segment", "-segment_frames",
       ",".join(map(str, GOP)), "-reset_timestamps", 1, temp / "src%d.mp4")
    mapping = frame_map()
    with av.open(str(temp/"src1.mp4")) as inp, av.open(str(temp/"sync.mp4"), "w") as out:
        if inp.streams.video[0].frames != len(mapping):
            raise ValueError("第 10 节局部与原片关键帧不符")
        stream = out.add_stream("libx264", rate=FPS)
        stream.width, stream.height, stream.pix_fmt = 1280, 720, "yuv420p"
        stream.options = {"preset": "veryfast", "crf": "15"}
        decoder = inp.decode(video=0)
        prev = -1
        for i, n in enumerate(mapping):
            while prev < n:
                frame = next(decoder)
                prev += 1
            frame.pts, frame.time_base = i, Fraction(1, FPS)
            for pkt in stream.encode(frame):
                out.mux(pkt)
        for pkt in stream.encode():
            out.mux(pkt)
    listing = temp / "picture.ffconcat"
    listing.write_text(f"ffconcat version 1.0\nfile src0.mp4\nduration {GOP[0]/FPS:.9f}\n"
                       f"file sync.mp4\nduration {len(mapping)/FPS:.9f}\nfile src2.mp4\n",
                       encoding="ascii")
    ff("-f", "concat", "-safe", 1, "-i", listing, "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", clean)


def verify_picture(clean):
    # Hash every decoded frame outside the two-GOP patch, including the S4
    # insert and V05. Check the four moving beats inside it against their map.
    def outer_hash(path):
        return ff("-i", path, "-map", "0:v:0", "-vf",
                  f"select='not(between(n,{GOP[0]},{GOP[1]-1}))'", "-fps_mode", "passthrough",
                  "-f", "hash", "-hash", "sha256", "-").decode().strip()
    src = BASE / "净画面.mp4"
    outside = outer_hash(clean)
    if outside != outer_hash(src):
        raise ValueError("局部镜头之外的画面有变")

    def gray(path):
        return np.frombuffer(ff("-ss", f"{GOP[0]/FPS:.8f}", "-i", path, "-map", "0:v:0",
                                "-frames:v", GOP[1]-GOP[0], "-vf", "scale=320:180,format=gray",
                                "-f", "rawvideo", "-"), dtype=np.uint8).reshape(-1, 180, 320)
    original, output = gray(src), gray(clean)
    # Watch the worst frame, not the mean over a long mostly static shot.
    error = max(np.abs(original[j].astype(int)-frame).mean()
                for j, frame in zip(frame_map(), output, strict=True))
    if error > .5:
        raise ValueError(f"局部画面与剪辑映射不符：{error:.3f}")
    return outside, float(error)


def scores(master, actual, times):
    result = []
    for sec in times:
        i = round(sec*SR)
        result.append(float(np.corrcoef(master[i:i+SR], actual[i:i+SR])[0, 1]))
    if not np.isfinite(result).all() or min(result) < .99:
        raise ValueError(f"导出声轨与时间线不符：{result}")
    return result


def deliver(out):
    if out.exists():
        raise FileExistsError(f"不覆盖已有交付：{out}")
    if any(sha(BASE/name) != digest for name, digest in SOURCE_HASHES.items()):
        raise ValueError("需要含 5:30 正式补句的原审核版")
    with wave.open(str(BASE/"全文旁白.wav"), "rb") as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth(), f.getnframes()) != (SR, 1, 2, TOTAL*SR//FPS):
            raise ValueError("源 WAV 格式或时长不符")
        source = np.frombuffer(f.readframes(f.getnframes()), "<i2")
    master, cues, edits = splice(source, srt(BASE/"zh-Hans.srt"))
    cursor = 0
    for edit in edits:
        a, b = edit["start_sample"], edit["end_sample"]
        if not np.array_equal(master[cursor:a], source[cursor:a]):
            raise ValueError("补录之外有原声被改动")
        cursor = b
    if not np.array_equal(master[cursor:], source[cursor:]):
        raise ValueError("末段原声被改动")
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        temp = Path(td).resolve()
        work = temp / "ready"
        work.mkdir()
        audio, clean, hard = (work/n for n in ("全文旁白.wav", "净画面.mp4", "微信硬字幕.mp4"))
        wav(audio, master)
        picture(temp, audio, clean)
        video, sound = streams(clean)
        if ((video["codec_name"], video["pix_fmt"], video["r_frame_rate"], int(video["nb_frames"]),
             sound["codec_name"]) != ("h264", "yuv420p", "24/1", TOTAL, "aac") or
            any(abs(float(s["duration"])-TOTAL/FPS) > .002 or float(s["start_time"]) != 0 for s in (video, sound))):
            raise ValueError("成片轨道、帧数或起止时间不符")
        outside, error = verify_picture(clean)
        correlation = scores(master, decode(clean), (237.4, 240.6, 243, 245, 333.5, 467, 506, 508.3, 512.4, 516.3, 518.4))
        sub = work / "zh-Hans.srt"
        sub.write_text(render_srt([dict(start=c.start/1000, end=c.end/1000, text=c.text)
                                   for c in cues]), encoding="utf-8")
        write_json(work/"zh-Hans.bcc", bcc(cues))
        if srt(sub) != cues or read_json(work/"zh-Hans.bcc") != bcc(cues):
            raise ValueError("外挂字幕时间线不符")
        burn(clean, cues, hard, temp)
        verify_burn(clean, hard, cues)
        reel = work / "两处补录连看.mp4"
        args = []
        for a, b in REEL:
            args += ["-ss", a, "-t", b-a, "-i", hard]
        ff(*args, "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", 17,
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", reel)
        ref = np.concatenate([master[round(a*SR):round(b*SR)] for a, b in REEL])
        if int(streams(reel)[0]["nb_frames"]) != len(ref)*FPS//SR:
            raise ValueError("局部连看片帧数不符")
        reel_scores = scores(ref, decode(reel), (4.25, 7, 14.5, 22))
        units = sum(e["usage_characters"] for e in edits)
        write_json(work/"验收.json", dict(edits=edits, fps=FPS, frames=TOTAL, duration_seconds=TOTAL/FPS,
                   sample_rate=SR, cues=len(cues), hard_sub_checked=len(cues), unchanged_pcm_outside_edits=True,
                   outside_picture_hash=outside, picture_patch_frames=GOP, max_patch_frame_mean_error=error,
                   min_aac_correlation=min(correlation), reel_ranges_seconds=REEL,
                   min_reel_correlation=min(reel_scores), usage_characters=units, estimated_cny=str(units*RATE),
                   platform_upload_tested=False))
        work.rename(out)
    print(f"{out}：{TOTAL/FPS:.3f} 秒；{len(cues)} 条字幕；两段实录共 {units} 个计费字符。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE/"output/diction-review-v1")
    deliver(parser.parse_args().out.resolve())
