"""Check the actual chapter 01-09 mux, including its reviewed prefix and source-locked speech."""

import argparse
import json
from math import ceil
from pathlib import Path
import re
import subprocess

import numpy as np

from opening_rough import FPS, stamp
from render_rank_rough import HASSE_END, PREFIX, VOICE_AT, all_cues
from v05_assets import AUDIO, HERE, W, WIRES, timeline
from v05_style import compare_frame


def output(*args, text=False):
    return subprocess.check_output(args, text=text)


def frames(movie, duration=HASSE_END):
    limit = [] if duration is None else ["-t", str(duration)]
    hashes = output("ffmpeg","-v","error","-xerror","-i",movie,"-map","0:v", *limit,
                    "-f","framehash","-hash","CRC32","-",text=True)
    return [line.rsplit(",",1)[1] for line in hashes.splitlines() if not line.startswith("#")]


def check_captions(movie, data):
    srt = output("ffmpeg","-v","error","-i",movie,"-map","0:s","-f","srt","-",text=True)
    actual = []
    for cue in srt.strip().split("\n\n"):
        _, times, *text = cue.splitlines()
        actual.append((times,"".join(text)))
    expected = all_cues(data)
    assert actual == [(f"{stamp(a)} --> {stamp(b)}", text) for a,b,text in expected]
    script = (HERE.parent/"narration-v2.md").read_text(encoding="utf-8")
    speech = re.split(r"(?m)^## \d\d [^\n]+\n",script)[1:10]
    words = "".join(line.replace("**","") for chapter in speech for line in chapter.splitlines()
                    if line and not line.startswith(">") and line not in ("旁白：","原声转写："))
    assert "".join(text for _,text in actual) == words
    return len(actual)


def check_sound(movie, data):
    def pcm(path):
        return np.frombuffer(output("ffmpeg","-v","error","-xerror","-i",path,"-map","0:a:0",
                                    "-f","f32le","-"),dtype="<f4")
    audio, original = pcm(movie), pcm(AUDIO)
    first = VOICE_AT*32000
    assert np.max(np.abs(audio[:first-1024])) < 1e-4
    delivered = audio[first:]
    assert abs(len(delivered)-len(original)) <= 1024
    scores = []
    for segment in data["segments"]:
        lo,hi = [round(segment[key]*32000) for key in ("speech_start","speech_end")]
        scores.append(np.corrcoef(original[lo:hi], delivered[lo:hi])[0,1])
    assert min(scores) > .995, scores
    return min(scores)


def check_geometry(movie):
    def image(t):
        return np.array(compare_frame(movie,t,(1280,720)))
    def color(frame,row,col,shift=0,dx=0,dy=0):
        x = round(640+90*(-2.65+shift+(col-.5)*1.02))+dx
        y = round(360-90*(2.17-(row-.5)*1.02))+dy
        return np.median(frame[y-1:y+2,x-1:x+2],axis=(0,1))
    def near(sample,hex_color,tol=32):
        return max(abs(sample-np.array(tuple(bytes.fromhex(hex_color[1:]))))) < tol
    witness = image(HASSE_END+10.9)
    assert near(color(witness,1,2,3.6),WIRES[1]) and not near(color(witness,2,1,3.6),WIRES[1])
    for t,shift in ((HASSE_END+27,-1.85),(VOICE_AT+.75,0),(VOICE_AT+37,0),(VOICE_AT+59.8,0)):
        frame = image(t)
        for i,(row,ink) in enumerate(zip(W,WIRES),1):
            assert near(color(frame,row,i,shift),ink), (t,i)
    for t,q in ((27,1),(31,2),(35,3)):
        frame = image(HASSE_END+t)
        # Sample away from the dot to distinguish shaded cells from their contents.
        for row,col in ((1,1),(1,2),(1,3),(2,1)):
            green = color(frame,row,col,-1.85,dx=25)[1]
            assert (green > 44) == (row==1 and col<=q), (t,row,col,green)
    twice, once = [image(VOICE_AT+t) for t in (49.95,51.55)]
    for frame in (twice,once):
        assert near(color(frame,1,2,dx=16,dy=-16),"#7AD2EF",55)
    assert near(color(twice,1,2,dx=16,dy=16),"#EBA7C9",55)
    assert not near(color(once,1,2,dx=16,dy=16),"#EBA7C9",55)


def check_local_patch(movie, baseline):
    from verify_length_hasse import check_s4_frames
    check_s4_frames(movie)
    old, new = frames(baseline, None), frames(movie, None)
    assert len(old) == len(new)
    changed = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    assert changed and changed[0] >= 341*FPS and changed[-1] < 363*FPS, (
        "Unexpected changes outside the S4 shot", changed[:1], changed[-1:])
    def audio_hash(path):
        return output("ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-c", "copy",
                      "-f", "streamhash", "-hash", "sha256", "-")
    assert audio_hash(movie) == audio_hash(baseline), "AAC packets changed"
    print(f"Only frames {changed[0]}..{changed[-1]} differ; AAC payload identical.")


def verify(movie, prefix=PREFIX, local_baseline=None):
    data = timeline()
    streams = json.loads(output("ffprobe","-v","error","-show_streams","-of","json",movie))["streams"]
    video,audio,subs = streams
    end = VOICE_AT+data["duration_seconds"]
    assert (video["codec_name"],video["width"],video["height"],video["r_frame_rate"],
            int(video["nb_frames"])) == ("h264",1280,720,"24/1",ceil(end*FPS))
    assert abs(float(video["duration"])-end)<1/FPS
    assert audio["codec_name"]=="aac" and audio["channels"]==1 and audio["sample_rate"]=="32000"
    assert abs(float(audio["start_time"])) < .001 and abs(float(audio["duration"])-end) < 1/FPS
    assert subs["codec_name"]=="mov_text" and subs["tags"]["language"]=="zho"
    count = check_captions(movie,data)
    score = check_sound(movie,data)
    check_geometry(movie)
    old, new = frames(prefix), frames(movie)
    assert len(old)==HASSE_END*FPS and old==new
    if local_baseline:
        check_local_patch(movie, local_baseline)
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",movie,"-map","0:v","-f","null","-"],check=True)
    print(f"{video['nb_frames']} frames; {count} subtitle cues; reviewed prefix identical; "
          f"six speech segments at {VOICE_AT}s, min PCM correlation {score:.6f}; geometry OK.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie",type=Path)
    parser.add_argument("--prefix", type=Path, default=PREFIX)
    parser.add_argument("--local-baseline", type=Path)
    args = parser.parse_args()
    verify(args.movie, args.prefix, args.local_baseline)
