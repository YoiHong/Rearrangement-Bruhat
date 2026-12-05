"""Export the silent 26-second S4 review with subtitles relative to its first frame."""

import argparse
import subprocess
from pathlib import Path

from length_hasse_rough import HASSE_CUES
from opening_rough import FPS, stamp


def export(movie, destination):
    start, end = 335.5, 361.5
    cues = [(max(a, start) - start, min(b, end) - start, text)
            for a, b, text in HASSE_CUES if a < end and start < b]
    srt = "\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}"
                      for i, (a, b, text) in enumerate(cues, 1)) + "\n"
    subprocess.run([
        "ffmpeg", "-v", "error", "-n", "-i", str(movie), "-f", "srt", "-i", "pipe:0",
        "-map", "0:v:0", "-map", "1:s:0", "-vf",
        f"trim=start_frame={round(start*FPS)}:end_frame={round(end*FPS)},setpts=N/({FPS}*TB)",
        "-c:v", "libx264", "-crf", "17", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:s", "mov_text", "-metadata:s:s:0", "language=zho", "-disposition:s:0", "default",
        "-movflags", "+faststart", str(destination),
    ], input=srt.encode("utf-8"), check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(args.movie, args.destination)
