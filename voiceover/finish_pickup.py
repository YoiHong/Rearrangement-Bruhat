"""Fit the single approved S4 pickup to the master, without any synthesis calls."""

import argparse
import hashlib
import math
from pathlib import Path
import tempfile
import wave

import numpy as np

from minimax_tts import build_request, fingerprint, read_json, write_json
from polish_review import (AFTER, BASE, BEFORE, FPS, HERE, RATE, SAY, SOURCE, SR, Cue, bcc, burn,
                           decode, ff, pickup_spec, srt, streams, track, verify_burn, wav)
from prepare_production import billing_units
from prepare_timing import render_srt


PICKUP = HERE/"output/pickup_ch07_height_v1/d60928b2d45b824f"
SHA = "b87e63deafe8ab50da454c82fb08af804cfccdfd568f62ba93816a6205725a9f"
FLAGS = (("数一共有几对，就得到这个排列的长度。","shǔ"),
         ("列的分界之后才放一，行的分界之后才放一；","háng"),
         ("两排数仍然从小到大，配对和仍然只数右下角。","shù / shǔ"))
PROPOSED = (("06","这样的交叉有几对，这个排列的长度就是几。"),
            ("10","竖线右边填一，横线下边填一。两排还是从小到大。右下角有几个点，配对和就是几。"))


def approved_voice():
    payload = build_request(pickup_spec())
    info = read_json(PICKUP/"manifest.json")
    raw = read_json(PICKUP/"subtitles.raw.json")
    audio = PICKUP/"audio.mp3"
    if (read_json(PICKUP/"request.json")!=payload or fingerprint(payload)!=PICKUP.name or
        info["fingerprint"]!=PICKUP.name or info["extra_info"]["usage_characters"]!=48 or
        "".join(c["text"] for c in raw)!="".join(SAY) or
        hashlib.sha256(audio.read_bytes()).hexdigest()!=SHA):
        raise ValueError("补录音源或台词指纹不符")
    return decode(audio)


def edit(pcm, voice, cues):
    idx, = (i for i,c in enumerate(cues) if c.text==BEFORE)
    gold = cues[idx+1]
    if gold.text!=AFTER or gold.start-cues[idx].end!=171:
        raise ValueError("需要已审第 07 节的原始换句")
    # Insert in the old quiet gap. Count both the pickup's natural decay
    # and the incoming consonant's lead-in as part of the half-second beat.
    cut = round((gold.start-55)*SR/1000)
    if np.abs(pcm[cut-160:cut+160].astype(int)).max()>8:
        raise ValueError("原片剪点不在静音区")
    threshold = 96
    activity = np.flatnonzero(np.abs(voice.astype(int))>threshold)
    on,off = int(activity[0]),int(activity[-1])+1
    lead = int(np.flatnonzero(np.abs(pcm[cut:cut+SR].astype(int))>threshold)[0])
    frames = math.ceil((off+SR//2-lead)*FPS/SR)
    extra = round(frames*SR/FPS)
    before = extra+lead-off-SR//2
    after = extra-before-len(voice)
    if not (0<=before<=math.ceil(SR/FPS) and after>=0 and SR*.03<lead<SR*.30):
        raise ValueError("已有停顿不适合当前剪点")
    master = np.concatenate([pcm[:cut],np.zeros(before,"<i2"),voice,np.zeros(after,"<i2"),pcm[cut:]])
    start = cut+before
    end = start+off
    resume = cut+extra+lead
    ms = lambda sample: round(sample*1000/SR)
    # The provider returned one sentence. Its comma is a stable measured
    # pause (~1.8–2.25 s); show the second line at the next syllable onset.
    window = voice[:len(voice)//320*320].astype(float).reshape(-1,320)
    rms = np.sqrt(np.mean(window**2,axis=1))
    if rms[185:220].max()>80:
        raise ValueError("补录逗号处的停顿与核对版本不一致")
    second = (220+int(np.flatnonzero(rms[220:250]>90)[0]))*320
    shift = round(frames*1000/FPS)
    new = [*cues[:idx+1],Cue(ms(start+on),ms(start+second),SAY[0]),
           Cue(ms(start+second),ms(end),SAY[1]),
           Cue(ms(resume),gold.end+shift,gold.text),
           *(Cue(c.start+shift,c.end+shift,c.text) for c in cues[idx+2:])]
    if not all(a.start<a.end<=b.start for a,b in zip(new,new[1:])) or resume-end!=SR//2:
        raise ValueError("新字幕重叠或停顿不符")
    return master,new,dict(cut_sample=cut,voice_sample=start,voice_end_sample=end,
                           resume_sample=resume,hold_samples=resume-end,added_frames=frames,
                           source_transition_frame=round(gold.start*FPS/1000))


def deliver(out):
    if out.exists():
        raise FileExistsError(f"不覆盖已有交付：{out}")
    old = srt(BASE/"zh-Hans.srt")
    if len(old)!=183 or track(SOURCE)!=old:
        raise ValueError("审核版字幕不匹配")
    with wave.open(str(BASE/"全文旁白.wav"),"rb") as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(SR,1,2):
            raise ValueError("源 WAV 格式不符")
        pcm = np.frombuffer(f.readframes(f.getnframes()),dtype="<i2")
    voice = approved_voice()
    master,cues,report = edit(pcm,voice,old)
    extra = report["added_frames"]
    total = int(streams(SOURCE)[0]["nb_frames"])+extra
    cut = report["source_transition_frame"]
    resume = report["resume_sample"]
    lag = math.ceil(resume*FPS/SR)-extra-cut
    if not 0<=lag<=6:
        raise ValueError("金色路径换镜与新语音起点不符")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        temp = Path(td).resolve()
        work = temp/"ready"
        work.mkdir()
        clean,hard = work/"净画面.mp4",work/"微信硬字幕.mp4"
        wav(work/"全文旁白.wav",master)
        # Extend just the two-layer still; recover the sub-frame/voice offset
        # over the first second of the original transition, not across V05.
        retime = (f"settb=1/24000,setpts='1000*(N+if(gte(N,{cut}),{extra}"
                  f"+max(0,{lag}*(1-(N-{cut})/24)),0))',fps=24")
        ff("-i",SOURCE,"-i",work/"全文旁白.wav","-vf",retime,"-map","0:v:0","-map","1:a:0",
           "-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",
           "-c:a","aac","-b:a","128k","-movflags","+faststart",clean)
        sub = work/"zh-Hans.srt"
        sub.write_text(render_srt([dict(start=c.start/1000,end=c.end/1000,text=c.text)
                                   for c in cues]),encoding="utf-8")
        write_json(work/"zh-Hans.bcc",bcc(cues))
        if srt(sub)!=cues or read_json(work/"zh-Hans.bcc")!=bcc(cues):
            raise ValueError("独立字幕与精修时间线不一致")
        v,a = streams(clean)
        if int(v["nb_frames"])!=total or abs(float(a["duration"])-total/FPS)>.002:
            raise ValueError("新片帧数或音轨时长不符")
        actual = decode(clean)
        vstart = report["voice_sample"]
        # Compare before the insert, the new voice, the next phrase, and V05.
        tests = [round(328*SR),vstart+SR,resume,round((434.25+extra/FPS+31)*SR)]
        scores = [float(np.corrcoef(master[i:i+SR],actual[i:i+SR])[0,1]) for i in tests]
        if (not np.isfinite(scores).all() or min(scores)<.99 or
            np.abs(actual[report["voice_end_sample"]+320:resume-320].astype(int)).max()>160):
            raise ValueError("成片声轨或停顿核验失败")
        burn(clean,cues,hard,temp)
        verify_burn(clean,hard,cues)
        ff("-ss",323,"-i",hard,"-t",15+extra/FPS,"-map","0:v","-map","0:a",
           "-c:v","libx264","-preset","veryfast","-crf","17","-c:a","aac","-b:a","128k",
           "-movflags","+faststart",work/"0530正式补录.mp4")
        corrections = [dict(text=text,expected=sound,old_ms=next(c.start for c in old if c.text==text),
                            new_ms=next(c.start for c in cues if c.text==text)) for text,sound in FLAGS]
        draft = []
        for n,text in PROPOSED:
            spec = pickup_spec()
            spec.update(id=f"proposed_ch{n}_diction_v1",
                        segments=[dict(id=f"ch{n}_diction",text=text,display_text=text,
                                       pause_after=0,visual="仅替换作者标出的错读短句；尚未授权发送。")])
            units = billing_units(build_request(spec)["text"])
            draft.append(dict(chapter=n,spec=spec,units=units,estimated_cny=str(RATE*units)))
        write_json(work/"三处错读-待确认.json",dict(status="proposal_only",rows=corrections,proposals=draft))
        write_json(work/"验收.json",dict(**report,fps=FPS,sample_rate=SR,frames=total,cues=len(cues),
                   added_seconds=extra/FPS,duration_seconds=total/FPS,correlations=scores,
                   pickup_sha256=SHA,usage_characters=48,estimated_cny=str(48*RATE)))
        work.rename(out)
    print(f"{out}：{total/FPS:.3f} 秒；{len(cues)} 条字幕；句末停顿 {report['hold_samples']/SR:.3f} 秒。")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=HERE/"output/pickup-review-v1")
    deliver(parser.parse_args().out.resolve())
