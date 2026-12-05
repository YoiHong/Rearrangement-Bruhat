"""Offline checks for the chapter 01-07 review export."""

import argparse
from itertools import combinations, permutations
import json
from pathlib import Path
import re
import subprocess

import numpy as np

from opening_rough import FPS, stamp
from length_hasse_rough import (
    AFTER, CHAIN, CUES, HASSE_CUES, HASSE_END, LENGTH_CUES, ORDER_CUES, REVERSAL_CUES,
    S3_EDGES, S3_ROWS, S4_ROWS, SWAP_CUES, W, inversions, s4_covers,
)
from v05_assets import HERE
from v05_style import compare_frame


def check_examples():
    assert inversions(W) == ((1, 2), (1, 3))
    assert inversions(AFTER) == ((1, 3), (1, 4), (2, 3), (2, 4), (3, 4))
    assert [len(inversions(w)) for w in CHAIN] == [2, 3, 4, 5]
    for u, v, (i, j) in zip(CHAIN, CHAIN[1:], ((2, 3), (3, 4), (2, 3))):
        w = list(u)
        w[i-1], w[j-1] = w[j-1], w[i-1]
        assert tuple(w) == v
    covers = set()
    for u in permutations("123"):
        for i, j in combinations(range(3), 2):
            v = list(u)
            v[i], v[j] = v[j], v[i]
            if len(inversions(v)) == len(inversions(u))+1:
                covers.add(("".join(u), "".join(v)))
    assert len(S3_EDGES) == 8 and set(S3_EDGES) == covers
    assert {w for row in S3_ROWS for w in row} == {"".join(w) for w in permutations("123")}
    assert all(len(inversions(w)) == k for k, row in enumerate(S3_ROWS) for w in row)
    assert {w for row in S4_ROWS for w in row} == {"".join(w) for w in permutations("1234")}
    assert all(len(inversions(w)) == k for k, row in enumerate(S4_ROWS) for w in row)
    edges = set(s4_covers())
    assert len(edges) == 58
    assert {v for u, v in edges if u == "3124"} == {"4123", "3214", "3142"}
    assert "1432" in S4_ROWS[3] and "3124" in S4_ROWS[2]
    words = ["".join(map(str, w)) for w in CHAIN]
    assert set(zip(words, words[1:])) <= edges
    # Cross-check the entire rendered graph against the artwork used for V07.
    v07 = (HERE.parent/"static/scenes.tex").read_text(encoding="utf-8").split("{V07}", 1)[1]
    block = v07.split(r"\foreach \aa/\bb in {", 1)[1].split("}", 1)[0]
    assert set(re.findall(r"(\d{4})/(\d{4})", block)) == edges


def check_s4_frames(movie):
    def frame(t):
        return np.asarray(compare_frame(movie, t, (1280, 720))).astype(int)
    def patch(img, x, y, rx, ry):
        cx, cy = round(640+x*90), round(360-y*90)
        return img[cy-ry:cy+ry+1, cx-rx:cx+rx+1]

    # Inspect the inside of each plate (not its gold border) before and after the zoom.
    first, last = frame(343.15), frame(359.5)
    for x, k in ((-3.8, 2), (-2.85, 3), (1.9, 4), (1.9, 5)):
        labels = [patch(img, x, -2.13+.74*k, 23, 7) for img in (first, last)]
        for label in labels:
            r, g, b = label.transpose(2, 0, 1)
            assert np.count_nonzero((r > 130) & (g > 95) & (r-b > 55)) > 20, (x, k)
        assert np.abs(labels[0]-labels[1]).mean() < 6, (x, k)

    fan = frame(351.5)
    for j in range(6):
        mid_x = (-2.76 + (j-2.5)*1.84)/2
        pixels = patch(fan, mid_x, -.015, 5, 4)
        r, g, b = pixels.transpose(2, 0, 1)
        assert np.any((g > 150) & (g-r > 18) & (g-b > 12)) == (j < 3), j
    print("S4 close-up: three outgoing edges; all four gold labels return to their V07 positions.")


def check_movie(movie):
    streams = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]))["streams"]
    video, sub = streams
    assert (video["codec_name"], video["width"], video["height"], video["r_frame_rate"],
            int(video["nb_frames"])) == ("h264", 1280, 720, f"{FPS}/1", HASSE_END*FPS)
    assert abs(float(video["duration"])-HASSE_END) < 1/FPS
    assert sub["codec_name"] == "mov_text" and sub["tags"]["language"] == "zho"
    cues = CUES + REVERSAL_CUES + ORDER_CUES + SWAP_CUES + LENGTH_CUES + HASSE_CUES
    assert all(a < b for a, b, _ in cues)
    assert all(c[1] <= d[0] for c, d in zip(cues, cues[1:]))
    wanted = [(f"{stamp(a)} --> {stamp(b)}", text) for a, b, text in cues]
    srt = subprocess.check_output(["ffmpeg", "-v", "error", "-i", movie, "-map", "0:s:0",
                                   "-f", "srt", "-"], text=True)
    actual = []
    for block in srt.strip().split("\n\n"):
        _, times, *text = block.splitlines()
        actual.append((times, "".join(text)))
    assert actual == wanted, "Muxed subtitle text/timing differs from the edit."
    script = (HERE.parent/"narration-v2.md").read_text(encoding="utf-8")
    chapters = re.split(r"(?m)^## \d\d [^\n]+\n", script)[1:8]
    speech = "".join(line.replace("**", "") for chapter in chapters for line in chapter.splitlines()
                     if line and not line.startswith(">") and line != "旁白：")
    assert "".join(text for _, text in actual) == speech
    print(f"{len(actual)} cues match v2 and the edit; {HASSE_END*FPS} frames; no audio.")

    # Two lines of review captions can occupy the bottom 10% of the new shots.
    strip = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", "232", "-i", movie, "-map", "0:v", "-vf",
        "crop=1280:72:0:648,signalstats,metadata=print:key=lavfi.signalstats.YMAX:file=-",
        "-f", "null", "-"], text=True)
    luma = [int(y) for y in re.findall(r"YMAX=(\d+)", strip)]
    assert luma and max(luma) < 45, "New artwork enters the lower subtitle margin."
    print("Chapters 06-07 keep a 72 px clear subtitle margin.")


def frame_hashes(movie):
    output = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", movie,
                                      "-map", "0:v", "-t", "232", "-f", "framehash",
                                      "-hash", "CRC32", "-"], text=True)
    return [line.rsplit(",", 1)[1].strip() for line in output.splitlines()
            if line and not line.startswith("#")]


def check_prefix(movie, baseline):
    old, new = frame_hashes(baseline), frame_hashes(movie)
    assert len(old) == len(new) == 232*FPS
    # The revised heading enters at 148 s and fades out during the 164 s transition.
    assert old[:148*FPS] == new[:148*FPS] and old[165*FPS:] == new[165*FPS:]
    assert old[150*FPS] != new[150*FPS]
    print("Reviewed prefix: all decoded frames outside the title shot match the 01-05 baseline.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    check_examples()
    check_s4_frames(args.movie)
    check_movie(args.movie)
    if args.baseline:
        check_prefix(args.movie, args.baseline)
