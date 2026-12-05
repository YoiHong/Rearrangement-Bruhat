"""Render just chapters 10-11 and append them to the approved nine-chapter edit."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from manim import tempconfig

from ending_rough import CUES, Ending
from opening_rough import FPS, stamp
from render_rank_rough import all_cues, ffmpeg
from v05_assets import HERE, timeline


PREFIX = HERE/"output/rough-ch01-09-v04.mp4"


def video_info(movie):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", movie]
    ))["streams"][0]


def subtitle_file(path, cues):
    path.write_text("\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{txt}"
                                for i,(a,b,txt) in enumerate(cues, 1))+"\n", encoding="utf-8")


def deliver(work_file, stem):
    out = HERE/"output"
    dest = out/f"{stem}.mp4"
    version = 1
    while dest.exists():
        version += 1
        dest = out/f"{stem}-v{version:02}.mp4"
    with dest.open("xb") as target, work_file.open("rb") as source:
        shutil.copyfileobj(source,target)
    print(dest, flush=True)
    return dest


def render(prefix, reel=None):
    data = timeline()
    info = video_info(prefix)
    offset = int(info["nb_frames"])/FPS
    if (info["width"],info["height"],info["r_frame_rate"],int(info["nb_frames"])) != (1280,720,"24/1",13063):
        raise ValueError("需要已审的 24 fps 前九节粗剪")
    scratch = HERE/"tmp"
    scratch.mkdir(exist_ok=True)
    os.environ.setdefault("XDG_CACHE_HOME", str(scratch/"cache"))
    os.environ.setdefault("TEXMFVAR", str(scratch/"texmf-var"))
    with tempfile.TemporaryDirectory(dir=scratch,prefix="ending-") as tmp:
        work = Path(tmp)
        sub = work/"words.srt"
        sub_args = ["-c:s","mov_text","-metadata:s:s:0","language=zho",
                    "-metadata:s:s:0","handler_name=粗剪暂定旁白","-disposition:s:0","default"]
        if reel is None:
            with tempconfig({"media_dir":tmp,"renderer":"cairo","pixel_width":1280,"pixel_height":720,
                             "frame_rate":FPS,"disable_caching":True,"progress_bar":"none",
                             "verbosity":"WARNING","notify_outdated_version":False}):
                scene = Ending()
                scene.render()
                silent = Path(scene.renderer.file_writer.movie_file_path)
            subtitle_file(sub,CUES)
            raw_reel = work/"review.mp4"
            ffmpeg("-i",silent,"-i",sub,"-map","0:v:0","-map","1:s:0","-c:v","copy",
                   *sub_args,"-movflags","+faststart",raw_reel)
            reel = deliver(raw_reel, "ending-ch10-11")
        ffmpeg("-i",prefix,"-map","0:v:0","-c:v","copy",work/"prefix.mp4")
        ffmpeg("-i",reel,"-map","0:v:0","-c:v","copy",work/"tail.mp4")
        playlist = work/"edit.ffconcat"
        playlist.write_text(f"ffconcat version 1.0\nfile prefix.mp4\nduration {offset:.9f}\n"
                            "file tail.mp4\n",encoding="ascii")
        subtitle_file(sub,all_cues(data)+tuple((a+offset,b+offset,text) for a,b,text in CUES))
        movie = work/"full.mp4"
        ffmpeg("-f","concat","-safe","1","-i",playlist,"-i",prefix,"-i",sub,
               "-map","0:v:0","-map","1:a:0","-map","2:s:0","-c:v","copy","-c:a","copy",
               *sub_args,"-movflags","+faststart",movie)
        from verify_ending import verify
        verify(movie,prefix,reel)
        deliver(movie,"rough-ch01-11")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix",type=Path,default=PREFIX)
    parser.add_argument("--ending",type=Path,help="复用已有的第 10–11 节短片，只做封装与验证")
    args = parser.parse_args()
    render(args.prefix,args.ending)
