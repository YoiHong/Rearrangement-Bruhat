"""Check the actual review outputs: prefix, locked sound, complete script and point grids."""

import argparse
import json
from pathlib import Path
import re

import numpy as np

from ending_rough import CUES, END
from opening_rough import FPS, stamp
from order_swap_rough import AFTER
from render_ending import PREFIX, video_info
from render_rank_rough import all_cues
from v05_assets import HERE, W, WIRES, timeline
from v05_style import compare_frame
from verify_rank_rough import check_sound, frames, output


def captions(movie, cues):
    srt = output("ffmpeg","-v","error","-i",movie,"-map","0:s:0","-f","srt","-",text=True)
    actual = [block.splitlines()[1:] for block in srt.strip().split("\n\n")]
    assert actual == [[f"{stamp(a)} --> {stamp(b)}", text] for a,b,text in cues]
    assert all(a<b and (i==0 or cues[i-1][1]<=a) for i,(a,b,_) in enumerate(cues))


def image(movie, t):
    return np.asarray(compare_frame(movie,t,(1280,720))).astype(float)


def geometry(reel):
    for sec, p, q in ((56,2,3),(79,1,2),(85,2,1)):
        frame = image(reel,sec)
        for mid,w in ((-3.28,W),(3.28,AFTER)):
            for col in range(1,5):
                x = round(640+90*(mid+(col-2.5)*1.02*.68))
                for row in range(1,5):
                    y = round(360-90*(.52+(2.5-row)*1.02*.68))
                    patch = frame[y-1:y+2,x+17:x+20].mean(axis=(0,1))
                    mask = "NW" if patch[1]>40 and patch[1]-patch[0]>8 else (
                        "SE" if patch[0]>40 and patch[0]-patch[2]>9 else "plain")
                    expected = "NW" if row<=p and col<=q else (
                        "SE" if row>p and col>q else "plain")
                    assert mask==expected,(sec,mid,row,col,patch)
                    if w[col-1]==row:
                        ink = np.array(tuple(bytes.fromhex(WIRES[col-1][1:])))
                        sample = frame[y-1:y+2,x-1:x+2].mean(axis=(0,1))
                        assert max(abs(sample-ink))<28,(sec,mid,row,col,sample)
    for t in (5,18,34,56,68,85,100,116,124,142,168,174):
        img = image(reel,t)
        assert img[648:].max()<42,("subtitle area occupied",t)
        assert img[:,0:7].max()<42 and img[:,-7:].max()<42,("cropped text or diagram",t)
    for t in (142,168):
        img = image(reel,t)
        for x in (-4.36,-1.16):
            cx,cy = round(640+90*x),round(360-90*(-2.28+1.46))
            letters = img[cy-15:cy+15,cx+4:cx+59]
            assert (letters.min(axis=2)>130).sum()>80,("invisible S3 node label",t,x)
            wires = img[cy-17:cy+17,cx-61:cx]
            assert ((wires.max(axis=2)-wires.min(axis=2))>53).sum()>65,("invisible miniature",t,x)


def verify(movie, prefix, reel):
    data = timeline()
    count = int(video_info(prefix)["nb_frames"])
    offset = count/FPS
    for file,n in ((movie,count+END*FPS),(reel,END*FPS)):
        streams = json.loads(output("ffprobe","-v","error","-of","json","-show_streams",file))["streams"]
        video,sub = streams[0],streams[-1]
        assert (video["width"],video["height"],video["r_frame_rate"],int(video["nb_frames"])) == (1280,720,"24/1",n)
        assert abs(float(video["duration"])-n/FPS)<.01
        assert sub["codec_name"]=="mov_text" and sub["tags"]["language"]=="zho" and sub["disposition"]["default"]
    cues = all_cues(data)+tuple((offset+a,offset+b,s) for a,b,s in CUES)
    captions(reel,CUES)
    captions(movie,cues)
    script = (HERE.parent/"narration-v2.md").read_text(encoding="utf-8")
    chapters = re.split(r"(?m)^## \d\d [^\n]+\n",script)[1:]
    words = "".join(line.replace("**","") for chapter in chapters for line in chapter.splitlines()
                    if line and not line.startswith(">") and line not in ("旁白：","原声转写："))
    assert words=="".join(s for _,_,s in cues)
    def audio(file):
        return output("ffmpeg","-v","error","-i",file,"-map","0:a:0","-c","copy",
                      "-f","streamhash","-hash","sha256","-")
    assert audio(movie)==audio(prefix), "AAC packets changed"
    score = check_sound(movie,data)
    old, new = frames(prefix,None), frames(reel,None)
    assert len(old)==count and len(new)==END*FPS and frames(movie,None)==old+new
    assert abs(image(prefix,offset-.10)-image(reel,0)).mean()<2.5, "cut jumps at V05 exit"
    geometry(reel)
    print(f"Verified {count} reviewed frames + {len(new)} ending frames, {len(cues)} cues, "
          f"AAC unchanged, minimum V05 correlation {score:.6f}; geometry and margins OK.",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie",type=Path)
    parser.add_argument("--prefix",type=Path,default=PREFIX)
    parser.add_argument("--ending",type=Path,default=HERE/"output/ending-ch10-11-v02.mp4")
    args=parser.parse_args()
    verify(args.movie,args.prefix,args.ending)
