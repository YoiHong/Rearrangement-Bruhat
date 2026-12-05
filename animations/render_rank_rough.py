"""Append only chapters 08-09 to the reviewed MP4, offline, without re-encoding its video."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from manim import tempconfig

from length_hasse_rough import CUES, REVERSAL_CUES, ORDER_CUES, SWAP_CUES, LENGTH_CUES, HASSE_CUES, HASSE_END
from opening_rough import FPS, stamp
from rank_rough import FullV05, RankIntro, RANK_CUES, RANK_SECONDS
from v05_assets import AUDIO, HERE, timeline


PREFIX = HERE/"output/rough-ch01-07-v04.mp4"
VOICE_AT = HASSE_END + RANK_SECONDS


def all_cues(data):
    prefix = CUES + REVERSAL_CUES + ORDER_CUES + SWAP_CUES + LENGTH_CUES + HASSE_CUES
    rank = tuple((HASSE_END+a,HASSE_END+b,text) for a,b,text in RANK_CUES)
    voice = tuple((VOICE_AT+c["start"], VOICE_AT+c["end"], c["text"]) for c in data["cues"])
    return prefix + rank + voice


def ffmpeg(*args):
    subprocess.run(["ffmpeg","-nostdin","-n","-v","error",*args], check=True)


def render(prefix, reuse_tail):
    data = timeline()
    if not prefix.is_file():
        raise FileNotFoundError(f"需要指定的前七节文件：{prefix}。不会改用其他版本。")
    scratch = HERE/"tmp"
    scratch.mkdir(exist_ok=True)
    os.environ.setdefault("XDG_CACHE_HOME",str(scratch/"cache"))
    os.environ.setdefault("TEXMFVAR",str(scratch/"texmf-var"))
    with tempfile.TemporaryDirectory(dir=scratch,prefix="rank-") as tmp:
        work = Path(tmp)
        ffmpeg("-i", prefix, "-map","0:v:0","-c:v","copy",work/"prefix.mp4")
        if reuse_tail:
            # The reviewed chapter 08 starts at an IDR frame at exactly 384 s.
            ffmpeg("-ss", str(HASSE_END), "-i", reuse_tail, "-map", "0:v:0",
                   "-c:v", "copy", work/"tail.mp4")
            entries = "file tail.mp4\n"
            sound, audio_args = reuse_tail, ["-c:a", "copy"]
        else:
            with tempconfig({"media_dir":str(work), "renderer":"cairo", "pixel_width":1280,
                             "pixel_height":720, "frame_rate":FPS, "disable_caching":True,
                             "progress_bar":"none", "verbosity":"WARNING", "notify_outdated_version":False}):
                for scene_type, name in ((RankIntro,"rank"),(FullV05,"voice")):
                    scene = scene_type()
                    scene.render()
                    Path(scene.renderer.file_writer.movie_file_path).rename(work/f"{name}.mp4")
            entries = f"file rank.mp4\nduration {RANK_SECONDS}\nfile voice.mp4\n"
            sound, audio_args = AUDIO, ["-af", f"adelay={VOICE_AT*32000}S:all=1",
                                        "-c:a", "aac", "-b:a", "128k"]
        # Scene containers round partial-clip durations; the editorial cuts are exact frames.
        playlist = work/"video.ffconcat"
        playlist.write_text(f"ffconcat version 1.0\nfile prefix.mp4\nduration {HASSE_END}\n"
                            + entries, encoding="ascii")
        srt = work/"words.srt"
        srt.write_text("\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}"
                                   for i,(a,b,text) in enumerate(all_cues(data),1)), encoding="utf-8")
        ready = work/"ready.mp4"
        ffmpeg("-f","concat","-safe","1","-i",playlist,"-i",sound,"-i",srt,
               "-map","0:v:0","-map","1:a:0","-map","2:s:0","-c:v","copy", *audio_args,
               "-c:s","mov_text","-metadata:s:s:0","language=zho",
               "-metadata:s:s:0","handler_name=粗剪旁白（第九节为原声）","-disposition:s:0","0",
               "-map_metadata","1","-movflags","+faststart+use_metadata_tags",ready)
        from verify_rank_rough import verify
        try:
            verify(ready, prefix, reuse_tail)
        except Exception:
            diagnostic = scratch/f"{work.name}-check.mp4"
            ready.rename(diagnostic)
            print(f"未通过验证，诊断片仅存放在 {diagnostic}", flush=True)
            raise
        name = "rough-ch01-09"
        dest = HERE/"output"/f"{name}.mp4"
        version = 1
        while dest.exists():
            version += 1
            dest = HERE/"output"/f"{name}-v{version:02}.mp4"
        with dest.open("xb") as target, ready.open("rb") as source:
            shutil.copyfileobj(source,target)
        print(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path, default=PREFIX)
    parser.add_argument("--reuse-tail", type=Path, help="第 07 节局部修订：复制旧片第 08–09 节和整个音轨")
    args = parser.parse_args()
    render(args.prefix, args.reuse_tail)
