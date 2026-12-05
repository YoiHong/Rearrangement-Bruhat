"""Offline subtitle delivery, original-voice pronunciation reel and S4 insert audition."""

import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assemble_review import FPS, SR, decode
from minimax_tts import build_request, read_json, write_json
from prepare_production import Cue, HERE, RATE, billing_units, clock, track
from prepare_timing import srt_clock


BASE = HERE/"output/voiced-review-v1"
SOURCE = BASE/"全文配音审核.mp4"
SAY = ("光看谁画得高还不够，", "还要看能不能沿着边往上走到它。")
BEFORE = "右边这个点也高一层，却没有一条边通向它。"
AFTER = "再看刚才那条金色的路："
VERBS = ("数一共有", "数出来", "数一遍", "数出一块", "数右下角")
FONT = "/System/Library/Fonts/Supplemental/Songti.ttc"


def ff(*args, cwd=None):
    return subprocess.check_output(["ffmpeg","-nostdin","-v","error","-n",*map(str,args)],cwd=cwd)


def srt(path):
    result = []
    for block in path.read_text(encoding="utf-8-sig").strip().split("\n\n"):
        _,times,text = block.splitlines()
        start,end = map(clock,times.split(" --> "))
        if start>=end or (result and start<result[-1].end):
            raise ValueError("字幕时码不正确")
        result.append(Cue(start,end,text))
    return result


def bcc(cues):
    return dict(font_size=.4,font_color="#FFFFFF",background_alpha=.5,background_color="#000000",
                Stroke="none",body=[{"from":c.start/1000,"to":c.end/1000,"location":2,
                                     "content":c.text} for c in cues])


def streams(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
                                               "-of","json",path]))["streams"]


def stream_hash(path, stream):
    return ff("-i",path,"-map",f"0:{stream}:0","-c","copy","-f","streamhash","-hash","sha256","-")


def burn(src, cues, output, temp):
    """Use one transparent bitmap per caption; no dependency on the libass filter."""
    font = ImageFont.truetype(FONT,39,index=1)
    with tempfile.TemporaryDirectory(dir=temp) as td:
        td = Path(td)
        clear = Image.new("RGBA",(1280,72))
        clear.save(td/"blank.png")
        frames = int(streams(src)[0]["nb_frames"])
        changes = {0:"blank.png"}
        for i,c in enumerate(cues):
            a,b = (math.ceil(v*FPS/1000) for v in (c.start,c.end))
            if abs(c.end-frames*1000/FPS)<1:
                b = frames
            if not 0<=a<b<=frames:
                raise ValueError(f"字幕越界：{c}")
            im = clear.copy()
            draw = ImageDraw.Draw(im)
            box = draw.textbbox((640,36),c.text,font=font,anchor="mm",stroke_width=2)
            if box[0]<45 or box[2]>1235 or box[1]<2 or box[3]>70:
                raise ValueError(f"字幕超出安全区：{c}")
            draw.text((640,36),c.text,font=font,anchor="mm",fill="#FAFAF8",
                      stroke_width=2,stroke_fill="#151619")
            name = f"c{i}.png"
            im.save(td/name)
            changes[a],changes[b] = name,"blank.png"
        # ffconcat needs a repeated terminal bitmap for the last duration.
        order = sorted(t for t in changes if t<frames)
        lines = ["ffconcat version 1.0"]
        for a,b in zip(order,order[1:]+[frames]):
            lines.extend([f"file {changes[a]}","option framerate 24",f"duration {(b-a)/FPS:.9f}"])
        lines.extend(["file blank.png","option framerate 24"])
        (td/"cues.ffconcat").write_text("\n".join(lines)+"\n",encoding="ascii")
        ff("-i",src,"-f","concat","-safe","0","-i","cues.ffconcat","-filter_complex",
           f"[0:v][1:v]overlay=x=0:y=639:format=yuv420,trim=end_frame={frames}[v]","-map","[v]","-map","0:a:0",
           "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
           "-c:a","copy","-movflags","+faststart",output,cwd=td)


def wav(path, samples):
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,SR,0,"NONE","uncompressed"))
        f.writeframes(samples.astype("<i2",copy=False).tobytes())


def phonetics(text):
    tags = []
    for i,ch in enumerate(text):
        if ch=="行":
            tags.append("háng")
        if ch=="数":
            tags.append("shǔ" if text[i:].startswith(VERBS) else "shù")
    return tags


def listening(cues, pcm, out):
    folder = out/"逐句原声"
    folder.mkdir()
    doc = ["# 数、行：实录复听索引", "时码对应 10:32 全文原声版。拼音按各字在本句的先后顺序列出，是应读音，不是对录音的自动判错。"
           "下表每行可单听原声，前后各留约 0.2 秒。行数和列数读 háng shù / liè shù。",
           "| 原片时间 | 本句 | 目标音 |", "|---|---|---|"]
    reel, offset, items = [],0,[]
    for i,c in enumerate(cues):
        tags = phonetics(c.text)
        if not tags:
            continue
        a,b = max(0,c.start-200)*32,min(len(pcm),(c.end+200)*32)
        samples = pcm[a:b].copy()
        ramp = np.linspace(0,1,160)
        samples[:160] = samples[:160]*ramp
        samples[-160:] = samples[-160:]*ramp[::-1]
        filename = f"{i+1:03}.wav"
        wav(folder/filename,samples)
        doc.append(f"| [{srt_clock(c.start/1000)}](逐句原声/{filename}) | {c.text} | {'、'.join(tags)} |")
        if "háng" in tags or "shǔ" in tags or "这些点数" in c.text:
            reel.extend([samples,np.zeros(SR//3,dtype="<i2")])
            items.append(f"- {srt_clock(offset/SR)[3:-4]}：{c.text}（{'、'.join(tags)}）")
            offset+=len(samples)+SR//3
    wav(out/"重点读音连听.wav",np.concatenate(reel))
    (out/"读音复核.md").write_text("\n".join(doc+["","## 重点连听（串听时码）",*items])+"\n",encoding="utf-8")


def pickup_spec():
    base = read_json(HERE/"sample_v05.json")
    settings = {k:base[k] for k in ("model","voice_id","speed","volume","pitch","language_boost")}
    return dict(settings,id="pickup_ch07_height_v1",segments=[
        dict(id="height",text="".join(SAY),display_text="".join(SAY),pause_after=0,
             visual="保持 S4 相邻层与 1432；在剪辑中按语音末端留半秒，勿在 TTS 中重复加停顿。")])


def guide_clip(src, cues, pcm, guide, output, temp):
    prev, = [c for c in cues if c.text==BEFORE]
    following = cues[cues.index(prev)+1]
    if following.text!=AFTER or following.start-prev.end!=171:
        raise ValueError("源版本不匹配：未找到原始 171 毫秒接缝")
    a,b = 323,338
    voice = decode(guide)
    idx = np.flatnonzero(np.abs(voice.astype(int))>max(30,np.abs(voice.astype(int)).max()*.007))
    if not len(idx) or idx[-1]-idx[0]<2*SR:
        raise ValueError("本地导听没有有效语音；不会生成无声替代")
    voice = voice[idx[0]:idx[-1]+1]
    cut = following.start*32
    hold = SR//2
    extra_frames = math.ceil((len(voice)+hold)*FPS/SR)
    extra = round(extra_frames*SR/FPS)
    # Pad before the guide only. The interval from its last sample to the
    # original next phrase is exactly 16000 samples, not 0.5 s plus old padding.
    pre = extra-hold-len(voice)
    whole = np.concatenate([pcm[a*SR:cut],np.zeros(pre),voice,np.zeros(hold),pcm[cut:b*SR]])
    timing = (cut-a*SR+pre)/SR
    delta = extra/SR
    new = []
    for c in cues:
        if c.start>=b*1000 or c.end<=a*1000:
            continue
        shift = round(delta*1000) if c.start>=following.start else 0
        new.append(Cue(max(c.start,a*1000)-a*1000+shift,min(c.end,b*1000)-a*1000+shift,c.text))
    # Find the comma pause near 40% of the local guide. This is a scratch
    # rhythm reference only; use real cue boundaries for the final pickup.
    blocks = len(voice)//320
    env = np.square(voice[:blocks*320].reshape(blocks,320).astype(float)).mean(axis=1)
    lo,hi = int(blocks*.29),int(blocks*.49)
    middle = timing+(lo+int(np.argmin(np.convolve(env,np.ones(8)/8,"same")[lo:hi])))/100
    points = [round(t*1000) for t in (timing,middle,timing+len(voice)/SR)]
    new.extend(Cue(x,y,txt) for x,y,txt in zip(points,points[1:],SAY))
    new.sort(key=lambda c:c.start)
    start_frame = round((following.start/1000-a)*FPS)
    audio = temp/"review.wav"
    wav(audio,whole)
    clean = temp/"hold.mp4"
    ff("-ss",a,"-t",b-a,"-i",src,"-i",audio,"-filter_complex",
       f"[0:v]split[p][q];[p]trim=end_frame={start_frame},setpts=PTS-STARTPTS,"
       f"tpad=stop_mode=clone:stop={extra_frames}[left];[q]trim=start_frame={start_frame},"
       "setpts=PTS-STARTPTS[right];[left][right]concat=n=2:v=1:a=0[v]",
       "-map","[v]","-map","1:a","-c:v","libx264","-preset","veryfast","-crf","16",
       "-c:a","aac","-b:a","128k","-pix_fmt","yuv420p",clean)
    burn(clean,new,output,temp)
    return dict(old_gap_ms=following.start-prev.end,hold_samples=hold,rate=SR,
                inserted_frames=extra_frames,guide_only=True,guide_start=timing,
                guide_end=points[-1]/1000,return_to_gold=(following.start/1000-a)+delta)


def verify_burn(source, hard, cues):
    streams_h = streams(hard)
    if [s["codec_type"] for s in streams_h]!=["video","audio"] or streams_h[0]["nb_frames"]!=streams(source)[0]["nb_frames"]:
        raise ValueError("硬字幕版的轨道或帧数异常")
    if stream_hash(source,"a")!=stream_hash(hard,"a"):
        raise ValueError("硬字幕版不应改动原 AAC")
    def strip(p):
        return np.frombuffer(ff("-i",p,"-map","0:v:0","-vf","crop=1280:72:0:639,scale=320:18,format=gray",
                                "-an","-sn","-f","rawvideo","-"),dtype="u1").reshape(-1,18,320)
    original,baked = strip(source),strip(hard)
    for c in cues:
        f = round((c.start+c.end)*FPS/2000)
        if ((baked[f]>100)&(original[f]<60)).sum()<12:
            raise ValueError(f"成片像素中找不到字幕：{c}")
    if (baked[-1]>100).sum()>(original[-1]>100).sum()+8:
        raise ValueError("片尾仍有残留字幕")


def produce(out, guide):
    if out.exists():
        raise FileExistsError(f"不覆盖已有交付：{out}")
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        temp = Path(td).resolve()
        work = temp/"ready"
        work.mkdir()
        cues = srt(BASE/"zh-Hans.srt")
        if len(cues)!=183 or track(SOURCE)!=cues:
            raise ValueError("需要与已审 v1 一致的字幕")
        with wave.open(str(BASE/"全文旁白.wav"),"rb") as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(SR,1,2):
                raise ValueError("原声格式不符")
            pcm = np.frombuffer(f.readframes(f.getnframes()),dtype="<i2")
        listening(cues,pcm,work)
        spec = pickup_spec()
        write_json(work/"补录一句.json",spec)
        units = billing_units(build_request(spec)["text"])
        info = guide_clip(SOURCE,cues,pcm,guide,work/"0530衔接-临时导听.mp4",temp)
        clean,hard = work/"净画面-原声版.mp4",work/"微信硬字幕-原声版.mp4"
        ff("-i",SOURCE,"-map","0:v:0","-map","0:a:0","-c","copy","-movflags","+faststart",clean)
        shutil.copyfile(BASE/"zh-Hans.srt",work/"zh-Hans.srt")
        path = work/"zh-Hans.bcc"
        write_json(path,bcc(cues))
        restored = [Cue(round(r["from"]*1000),round(r["to"]*1000),r["content"]) for r in read_json(path)["body"]]
        if restored!=srt(work/"zh-Hans.srt") or stream_hash(clean,"v")!=stream_hash(SOURCE,"v"):
            raise ValueError("净版或独立字幕验证失败")
        burn(clean,cues,hard,temp)
        verify_burn(clean,hard,cues)
        write_json(work/"精修核验.json",dict(cues=len(cues),hard_sub_checked=len(cues),clip=info,
                   pickup_units=units,pickup_cny=str(units*RATE),paid_calls=0,platform_upload_tested=False))
        work.rename(out)
    print(f"{out}：183 条硬字幕、SRT/BCC 与音轨核验通过；另有局部导听，补录拟 {units} 计费字符。")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide",type=Path,required=True,help="本机制作的新增一句导听，非正式配音")
    parser.add_argument("--out",type=Path,default=HERE/"output/polish-v1")
    args = parser.parse_args()
    produce(args.out.resolve(),args.guide.resolve())
