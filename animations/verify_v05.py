"""Validate the actual muxed file (including the decoded audio and Cairo pixels)."""

import argparse
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from v05_assets import AUDIO, FPS, W, WIRES, timeline


def require(test, message):
    if not test:
        raise ValueError(message)


def decode(path, *args):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                                    "-i", str(path), *args, "-"])


def pixel_checks(path):
    def frame(t):
        raw = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-ss", str(t), "-i", str(path),
            "-map", "0:v:0", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ])
        return np.frombuffer(raw, np.uint8).reshape(480, 854, 3)

    def at(img, row, col, dx=0, dy=0):
        # Independent screen-space expectation for the reviewed 4x4 geometry.
        x = round(427 + (-5.15 + col - .5) * 60) + dx
        y = round(240 - (1.18 - row + .5) * 60) + dy
        return np.median(img[y-1:y+2, x-1:x+2], axis=(0, 1))

    def near(a, b):
        return np.max(np.abs(a - np.array(b))) < 20

    early, top, both, duplicate, repaired, final = [
        frame(t) for t in (37.1, 42.5, 46.4, 49.6, 51.5, 59.9)
    ]
    for img in (early, final):
        for col, (row, color) in enumerate(zip(W, WIRES), 1):
            require(near(at(img, row, col), tuple(bytes.fromhex(color[1:]))),
                    f"输入 {col} 的点位或配色不对")
    require(near(at(early, 3, 4), (255, 240, 197)), "右下计数区未显现")
    require(at(top, 2, 4).mean() + 10 < at(top, 3, 2).mean(), "上行遮罩不对")
    require(at(both, 3, 2).mean() + 10 < at(both, 3, 3).mean(), "左列遮罩不对")
    # Only the second strike disappears at the intersection; one strike remains.
    for dx, dy, expected in ((8, -8, (True, True)), (8, 8, (True, False))):
        states = tuple(at(img, 1, 2, dx, dy).mean() < 155 for img in (duplicate, repaired))
        require(states == expected, f"左上交集的扣除次数不对：{states}")
    require(near(at(final, 1, 1), (225, 242, 238)) and
            near(at(final, 3, 4), (255, 240, 197)), "末帧的左上、右下区域不对")


def verify(path):
    data = timeline()
    duration = data["duration_seconds"]
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ]))
    streams = info["streams"]
    require([s["codec_type"] for s in streams] == ["video", "audio"],
            "应各有一条视频和音频；句级字幕单独保留")
    v, a = streams
    n = math.ceil(FPS * duration)
    require((v["codec_name"], v["width"], v["height"], v["r_frame_rate"], int(v["nb_frames"]))
            == ("h264", 854, 480, f"{FPS}/1", n), f"视频格式或帧数不符：{v}")
    require(a["codec_name"] == "aac" and a["channels"] == 1 and a["sample_rate"] == "32000",
            "音轨编码、声道或采样率不符")
    for s in (v, a):
        require(abs(float(s["start_time"])) < 0.001 and
                abs(float(s["duration"]) - duration) < 1 / FPS, "音画起点或时长不符")
    require(abs(float(info["format"]["duration"]) - duration) < 1 / FPS, "容器时长不符")
    decode(path, "-map", "0:v:0", "-f", "null")

    def pcm(file):
        return np.frombuffer(decode(file, "-map", "0:a:0", "-f", "f32le"), dtype="<f4")

    source, delivered = pcm(AUDIO), pcm(path)
    require(abs(len(delivered) - len(source)) <= 1024, "AAC 尾帧以外存在增删")
    scores = []
    for s in data["segments"]:
        lo, hi = [round(s[k] * 32000) for k in ("speech_start", "speech_end")]
        x, y = source[lo:hi], delivered[lo:hi]
        scores.append(float(np.corrcoef(x, y)[0, 1]))
    require(min(scores) > 0.995, f"零偏移音轨相关性异常：{scores}")
    pixel_checks(path)
    print(f"{n} 帧 / {v['duration']} s；AAC {a['duration']} s；"
          f"六段音频零偏移相关系数 ≥ {min(scores):.5f}；点位、颜色、容斥抽帧通过。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mp4", type=Path)
    verify(parser.parse_args().mp4)
