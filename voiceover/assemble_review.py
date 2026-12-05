"""Assemble the approved 11-chapter edit from cached recordings. No API calls."""

import argparse
from bisect import bisect_left, bisect_right
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave

import av
import numpy as np

from minimax_tts import build_request, fingerprint, read_json, write_json
from prepare_production import Cue, HERE, ROOT, RATE, clock, spoken, track
from prepare_timing import align_segments, make_cues, render_srt


FPS, SR = 24, 32000
PACKAGE = HERE/"output/recording-v1"
SOURCE_FRAMES = 17335


def run(*args):
    return subprocess.check_output([str(arg) for arg in args])


def decode(path):
    return np.frombuffer(run("ffmpeg","-nostdin","-v","error","-i",path,"-map","0:a:0",
                             "-f","s16le","-ac","1","-ar",SR,"-"),dtype="<i2")


def saved_chapter(row):
    number = row["chapter"]
    if row["action"]=="reuse":
        audio = ROOT/row["audio"]
        if hashlib.sha256(audio.read_bytes()).hexdigest()!=row["audio_sha256"]:
            raise ValueError(f"第 {number} 节锁定音频有变")
    else:
        audio = HERE/"output"/f"narration_ch{number}"/row["fingerprint"]/"audio.mp3"
    directory = audio.parent
    spec = read_json(directory/"storyboard.json")
    manifest = read_json(directory/"manifest.json")
    payload = build_request(spec)
    if payload!=read_json(directory/"request.json") or fingerprint(payload)!=directory.name:
        raise ValueError(f"第 {number} 节缓存与请求不符")
    if row["action"]!="reuse" and spec!=read_json(PACKAGE/"requests"/f"ch{number}.json"):
        raise ValueError(f"第 {number} 节不对应本次送录稿")
    info = manifest["extra_info"]
    data = read_json(directory/"timeline.json")
    cues = make_cues(read_json(directory/"subtitles.raw.json"),data["duration_seconds"])
    if (not manifest["subtitles_saved"] or manifest["fingerprint"]!=directory.name or
        (info["audio_channel"],info["audio_sample_rate"])!=(1,SR) or
        cues!=data["cues"] or align_segments(spec,cues,data["duration_seconds"])!=data["segments"]):
        raise ValueError(f"第 {number} 节字幕或时间线不符")
    pcm = decode(audio)
    if abs(len(pcm)/SR-info["audio_length"]/1000)>.05 or not np.any(pcm):
        raise ValueError(f"第 {number} 节解码时长或波形异常")
    return audio,pcm,data,(0 if row["action"]=="reuse" else int(info["usage_characters"]))


def short_cues(source, raw, pcm):
    """Keep provider boundaries. Locate internal line breaks near phrase-energy dips."""
    text = "".join(c["text"] for c in raw)
    if "".join(c.text for c in source)!=text:
        raise ValueError("精排字幕与实录文字有差异")
    edges = [0]
    for c in raw:
        edges.append(edges[-1]+len(c["text"]))
    block = SR//100
    rms = np.sqrt(np.square(pcm[:len(pcm)//block*block].reshape(-1,block).astype(float)).mean(1))
    envelope = np.convolve(rms,np.ones(7)/7,mode="same")
    weights = np.cumsum([0]+[1.0 if ch.isalnum() else .50 for ch in text])

    def point(pos, end):
        i = (bisect_left(edges,pos) if end else bisect_right(edges,pos))-1
        a,b = raw[i]["start"],raw[i]["end"]
        u,v = edges[i:i+2]
        if pos in (u,v):
            return a if pos==u else b
        estimate = a+(b-a)*(weights[pos]-weights[u])/(weights[v]-weights[u])
        radius = min(.70,(estimate-a)*.24,(b-estimate)*.24)
        ix = np.arange(math.ceil((estimate-radius)*100),math.floor((estimate+radius)*100)+1)
        if len(ix)<2:
            return estimate
        cost = np.log1p(envelope[ix]) + 1.7*((ix/100-estimate)/radius)**2
        return int(ix[np.argmin(cost)])/100

    out,offset = [],0
    for c in source:
        a = point(offset,False)
        offset += len(c.text)
        b = point(offset,True)
        out.append(Cue(round(a*1000),round(b*1000),c.text))
    return out


def local_times(number, source, data, pcm):
    if number=="09":
        return [Cue(c.start-484000,c.end-484000,c.text) for c in source]
    if number=="07":
        blocks = (HERE/"subtitles/ch07.zh-Hans.srt").read_text(encoding="utf-8").strip().split("\n\n")
        result = []
        for block in blocks:
            _,times,text = block.splitlines()
            a,b = map(clock,times.split(" --> "))
            result.append(Cue(a,b,text))
        if [c.text for c in result]!=[c.text for c in source]:
            raise ValueError("第 07 节显示字幕与原剪辑不符")
        return result
    return short_cues(source,data["cues"],pcm)


def picture_map(old, new, frames, next_source, number):
    """Map output frame centers to the same narrated action in the reviewed picture."""
    if number=="09":
        return np.minimum(round(484*FPS)+np.arange(frames),round(next_source*FPS)-1)
    x,y = [0.0],[old[0].start/1000]
    for i,(src,dst) in enumerate(zip(old,new,strict=True)):
        end = src.end/1000
        if i+1==len(old) or src.end==old[i+1].start:
            end -= .5/FPS
        x.extend((dst.start/1000,dst.end/1000))
        y.extend((src.start/1000,end))
        # Hold the outgoing frame until the new phrase starts; don't introduce
        # the next answer during an actual thinking pause.
        if i+1<len(old) and src.end==old[i+1].start and new[i+1].start-dst.end>50:
            x.append(new[i+1].start/1000-.001)
            y.append(end)
    x.append(frames/FPS)
    y.append(next_source)
    if min(np.diff(x))<0 or min(np.diff(y))<0:
        raise ValueError(f"第 {number} 节映射倒序")
    times = np.interp((np.arange(frames)+.5)/FPS,x,y)
    return np.minimum(np.floor(times*FPS+.00001).astype(int),round(next_source*FPS)-1)


def encode(source, dest, indices):
    with av.open(str(source)) as movie, av.open(str(dest),"w") as output:
        inp = movie.streams.video[0]
        if (inp.frames,inp.average_rate,inp.width,inp.height)!=(SOURCE_FRAMES,FPS,1280,720):
            raise ValueError("源文件不是审核过的 720p24 粗剪")
        stream = output.add_stream("libx264",rate=FPS)
        stream.width,stream.height,stream.pix_fmt = 1280,720,"yuv420p"
        stream.options = {"preset":"veryfast","crf":"17"}
        decoder = movie.decode(inp)
        prev,frame = -1,None
        for i,idx in enumerate(indices):
            if idx<prev:
                raise ValueError("原片帧序倒退")
            while prev<idx:
                frame = next(decoder)
                prev+=1
            frame.pts,frame.time_base = i,Fraction(1,FPS)
            for packet in stream.encode(frame):
                output.mux(packet)
        for packet in stream.encode():
            output.mux(packet)


def check_images(source, movie, indices, chapters):
    def pixels(container, index):
        stream = container.streams.video[0]
        pts = round(Fraction(int(index),FPS)/stream.time_base)
        container.seek(max(0,pts-round(Fraction(1,FPS)/stream.time_base)),stream=stream)
        for frame in container.decode(stream):
            number = round(frame.pts*frame.time_base*FPS)
            if number==index:
                return frame.to_ndarray(format="gray")[::3,::3].astype(float)
            if number>index:
                break
        raise ValueError(f"找不到第 {index} 帧")
    samples = [round(c["start"]*FPS)+c["frames"]//2 for c in chapters]
    v05 = round(chapters[8]["start"]*FPS)
    samples.extend(v05+round(t*FPS) for t in (0,12,31,40,49,52,59))
    worst = 0.0
    with av.open(str(source)) as original, av.open(str(movie)) as rendered:
        for i in samples:
            a,b = pixels(original,indices[i]),pixels(rendered,i)
            mask = np.maximum(a,b)>60
            if mask.sum()<100:
                raise ValueError(f"采样帧 {i} 缺少可见图像")
            worst = max(worst,float(np.abs(a-b)[mask].mean()))
    if worst>5:
        raise ValueError(f"画面与已审镜头不符：前景平均亮度差 {worst:.2f}")
    return worst


def assemble(out):
    if out.exists():
        raise FileExistsError(f"不会覆盖已有导出：{out}")
    source = PACKAGE/"subtitle-review.mp4"
    remaining = track(source)
    master, captions, indices, chapters = [],[],[],[]
    rows = read_json(PACKAGE/"录音清单.json")["chapters"]
    if [r["chapter"] for r in rows]!=[f"{i:02}" for i in range(1,12)]:
        raise ValueError("清单不是完整十一节")
    frames, units = 0,0
    for row in rows:
        n = row["chapter"]
        audio,pcm,data,usage = saved_chapter(row)
        target = "".join(c["text"] for c in data["cues"])
        old,words = [],""
        while len(words)<len(target) and remaining:
            cue = remaining.pop(0)
            old.append(cue)
            words+=spoken(cue.text)
        if words!=target:
            raise ValueError(f"第 {n} 节不对应粗剪字幕")
        new = local_times(n,old,data,pcm)
        if any(c.end<=c.start or (i and c.start<new[i-1].end) for i,c in enumerate(new)):
            raise ValueError(f"第 {n} 节新时码有重叠或倒序")
        next_source = remaining[0].start/1000 if remaining else SOURCE_FRAMES/FPS
        # Retain chapter-end reading time only to the extent not already on tape.
        tail = max(.42,next_source-old[-1].end/1000)
        duration = max(len(pcm)/SR,new[-1].end/1000+tail)
        count = (round((next_source-484)*FPS) if n=="09" else math.ceil(duration*FPS))
        start_sample = round(frames*SR/FPS)
        size = round((frames+count)*SR/FPS)-start_sample
        master.append(np.pad(pcm,(0,size-len(pcm))))
        offset = round(start_sample*1000/SR)
        captions.extend(Cue(offset+c.start,offset+c.end,c.text) for c in new)
        indices.extend(picture_map(old,new,count,next_source,n))
        chapters.append(dict(chapter=n,title=row["title"],start_sample=start_sample,start=frames/FPS,
                             frames=count,audio=str(audio.relative_to(ROOT)),mp3_seconds=data["duration_seconds"],
                             decoded_samples=len(pcm),usage_new=usage,sha256=hashlib.sha256(audio.read_bytes()).hexdigest()))
        frames+=count
        units+=usage
    if remaining or len(captions)!=183 or units*RATE>Decimal("1.50"):
        raise ValueError("全文范围、字幕或预算不符")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)/"ready"
        work.mkdir()
        wavepath = work/"全文旁白.wav"
        with wave.open(str(wavepath),"wb") as wav:
            wav.setparams((1,2,SR,0,"NONE","uncompressed"))
            for chunk in master:
                wav.writeframes(chunk.tobytes())
        srt = work/"zh-Hans.srt"
        srt.write_text(render_srt([dict(start=c.start/1000,end=c.end/1000,text=c.text)
                                   for c in captions]),encoding="utf-8")
        video = Path(tmp)/"picture.mp4"
        encode(source,video,indices)
        movie = work/"全文配音审核.mp4"
        run("ffmpeg","-nostdin","-v","error","-n","-i",video,"-i",wavepath,"-i",srt,
            "-map","0:v","-map","1:a","-map","2:s","-c:v","copy","-c:a","aac","-b:a","128k",
            "-c:s","mov_text","-metadata:s:s:0","language=zho","-disposition:s:0","default",
            "-movflags","+faststart",movie)
        if track(movie)!=captions:
            raise ValueError("成片字幕与时间线不一致")
        actual = decode(movie)
        scores = []
        for ch,chunk in zip(chapters,master,strict=True):
            for frac in (.15,.5,.85):
                i = int(ch["decoded_samples"]*frac)
                at = ch["start_sample"]+i
                a,b = chunk[i:i+SR],actual[at:at+SR]
                scores.append(float(np.corrcoef(a,b)[0,1]))
        probe = json.loads(run("ffprobe","-v","error","-show_streams","-of","json",movie))["streams"]
        if (not np.isfinite(scores).all() or min(scores)<.975 or int(probe[0]["nb_frames"])!=frames
            or abs(float(probe[1]["duration"])-frames/FPS)>.04):
            raise ValueError(f"成片音画核验未通过：{min(scores):.5f}")
        picture_error = check_images(source,movie,indices,chapters)
        write_json(work/"录音验收.json",dict(frames=frames,fps=FPS,duration_seconds=frames/FPS,
                   chapters=chapters,new_usage=units,estimated_cny=str(units*RATE),
                   cues=len(captions),min_audio_correlation=min(scores),max_picture_mae=picture_error,
                   subtitle_note="保留接口句级边界；句内换行参考字数和波形，非逐词强制对齐。"))
        work.rename(out)
    print(f"{out}：{frames/FPS:.3f} 秒，{len(captions)} 条字幕；新增 {units} 字符，折合 {units*RATE} 元。")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=HERE/"output/voiced-review-v1")
    assemble(parser.parse_args().out)
