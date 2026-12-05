"""Render just the V05 review. No credential, network or speech synthesis access."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from v05_assets import AUDIO, FPS, HERE, timeline
from verify_v05 import verify


def next_output():
    directory = HERE / "output"
    stem = "V05-review-480p15"
    candidate = directory / f"{stem}.mp4"
    version = 1
    while candidate.exists():
        version += 1
        candidate = directory / f"{stem}-v{version:02}.mp4"
    return candidate


def render(output):
    timeline()
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"保留已有文件，请另选输出名：{output}")
    scratch = HERE / "tmp"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="render-", dir=scratch) as directory:
        work = Path(directory)
        # Keep font and TeX caches local, including on a fresh sandboxed run.
        env = {**os.environ, "XDG_CACHE_HOME": str(scratch / "cache"),
               "TEXMFVAR": str(scratch / "texmf-var")}
        subprocess.run([
            sys.executable, "-m", "manim", "render", "-ql", "--renderer", "cairo",
            "--fps", str(FPS), "-r", "854,480", "--progress_bar", "none", "-v", "WARNING",
            "--disable_caching", "--media_dir", str(work), str(HERE / "v05.py"), "V05",
        ], check=True, cwd=HERE, env=env)
        silent = work / "videos/v05/480p15/V05.mp4"
        ready = work / "V05-review.mp4"
        subprocess.run([
            "ffmpeg", "-nostdin", "-n", "-v", "error", "-i", str(silent), "-i", str(AUDIO),
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-map_metadata", "1", "-movflags", "+faststart+use_metadata_tags", str(ready),
        ], check=True)
        try:
            verify(ready)
        except Exception:
            diagnostic = scratch / f"{work.name}-check.mp4"
            ready.rename(diagnostic)
            print(f"未通过验证，仅保留诊断片：{diagnostic}", file=sys.stderr)
            raise
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as destination, ready.open("rb") as source:
            shutil.copyfileobj(source, destination)
    print(f"审核样片：{output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="新 MP4 路径；默认自动编号，绝不覆盖")
    args = parser.parse_args()
    render(args.output or next_output())
