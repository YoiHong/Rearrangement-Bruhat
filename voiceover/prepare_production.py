"""Prepare a subtitle review and chapter recording requests offline; never synthesize."""

import argparse
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

from minimax_tts import build_request, fingerprint, read_json, write_json
from prepare_timing import render_srt


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MOVIE = ROOT/"animations/output/rough-ch01-11-v02.mp4"
CACHE = HERE/"output/sample_v05/a8a3ceed51028bab"
RATE = Decimal("3.50") / 10000
LOCK_SHA = "e8cc6449de5a82037cf9f9cbfc4d8a9fa5f359024d8df5d05888a5377f033fff"
READINGS = {"强 Bruhat 序": "强布吕阿序", "Hasse 图": "哈塞图"}
CH07_CACHE = HERE/"output/narration_ch07/2194325202bce8eb"
CH07_SHA = "521be04c368b660ddbfe8709461f27326388b0db31641a2a08bad00f202c2cce"
BATCHES = (("01","02","03"), ("04","05","06"), ("08","10","11"))
# Keep the approved MP4 and its original script reproducible. Change only the
# corresponding subtitle cues and recording paragraphs in the post-audition edition.
RECORDING_EDITS = (
    ("10", "在强 Bruhat 序的图上，两个不同节点不可能互相走到。",
     "沿着这张图往上走，两个不同的节点不可能互相走到。"),
    ("11", "排序不等式告诉我们，哪种配法最大，哪种最小。",
     "排序不等式告诉我们哪种配法最大、哪种最小。"),
    ("11", "强 Bruhat 序把中间也画了出来：", "这张图把中间的配法也画出来了。"),
)
# Reader-facing cuts in the approved 129-cue edit. Anchors begin the NEXT subtitle.
BREAKS = {
    4: ("其他两张",), 7: ("顺着配",), 9: ("还会是",),
    16: ("再把这些",), 17: ("光这一条",), 20: ("不管换上", "配对和都"),
    25: ("假如中间", "你猜哪边"), 27: ("用的是",), 31: ("谁也不能",),
    33: ("允许有些",), 34: ("把配对和",), 38: ("原来分别",),
    40: ("排列就成了",), 43: ("较大的上端",), 44: ("乘以下面",),
    47: ("交换搭档",), 50: ("如果交换",), 53: ("三越过了",),
    54: ("数出来有五对",), 58: ("长度就",), 62: ("我们就把",),
    64: ("走出去",), 65: ("不必再连",), 66: ("就得到眼前",),
    68: ("中间两个排列",), 71: ("每走一步",), 77: ("那条从",),
    80: ("所以每列",), 82: ("可能多进来",), 83: ("这些点数",),
    91: ("比较对所有",), 92: ("让配对和",),
    93: ("那就选", "前面全是零"), 94: ("它对应的", "只要有一边"),
    96: ("把两条分界线", "右下角只有"), 98: ("再删掉", "不过左上角", "要补回来"),
    99: ("就是四减",), 101: ("它们不必",), 106: ("再补上",),
    111: ("减掉的",), 115: ("就把零和一",), 120: ("两个不同",),
    122: ("“一、三、二”",), 123: ("从哪一个",), 124: ("两种配法就",),
    126: ("哪种配法最大",), 129: ("现在都能",),
}
# Within V05 these are editorial phrase onsets from its actual audio pauses (seconds
# from the source MP3); provider sentence boundaries and all original gaps stay intact.
VOICE_CUTS = {93: (3.067,5.559), 94: (13.001,16.414), 96: (29.836,33.526),
              98: (43.728,47.660,50.642), 99: (55.473,)}
HOLDS = {"你会怎么分？": 2.0, "你猜哪边更省？": 3.0, "留下的是什么？": 2.0}


@dataclass(frozen=True)
class Cue:
    start: int  # milliseconds
    end: int
    text: str


def clock(s):
    h,m,sec,ms = map(int,re.fullmatch(r"(\d+):(\d{2}):(\d{2}),(\d{3})",s).groups())
    return ((h*60+m)*60+sec)*1000+ms


def track(movie):
    s = subprocess.check_output(["ffmpeg","-v","error","-i",movie,"-map","0:s:0","-f","srt","-"],
                                encoding="utf-8")
    result = []
    for group in s.strip().split("\n\n"):
        _, time, *lines = group.splitlines()
        a,b = map(clock,time.split(" --> "))
        if a>=b or (result and a<result[-1].end):
            raise ValueError("字幕时码重叠或倒序")
        result.append(Cue(a,b,"".join(lines)))
    return result


def width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in ("W","F","A") else 1 for ch in text)


def split(cue, anchors):
    offsets = [0]
    for first in anchors:
        offsets.append(cue.text.index(first,offsets[-1]+1))
    return [cue.text[a:b] for a,b in zip(offsets,offsets[1:]+[len(cue.text)])]


def refine(original):
    output = []
    for i,c in enumerate(original,1):
        parts = split(c,BREAKS.get(i,()))
        if i in VOICE_CUTS:
            cuts = [484000+round(t*1000) for t in VOICE_CUTS[i]]
        else:
            weights = [width(p) for p in parts]
            cuts = [c.start+round((c.end-c.start)*sum(weights[:n])/sum(weights))
                    for n in range(1,len(parts))]
        cues = [Cue(a,b,p) for a,b,p in zip([c.start]+cuts,cuts+[c.end],parts,strict=True)]
        for line in cues:
            if width(line.text)>44 or line.end-line.start<850:
                raise ValueError(f"需复审第 {i} 条行宽或读时：{line}")
        output.extend(cues)
    return output


def chapters(script):
    titles = re.split(r"(?m)^## (\d{2}) ([^\n]+)\n",script)[1:]
    out = {}
    for num,title,body in zip(titles[::3],titles[1::3],titles[2::3],strict=True):
        label = "原声转写：" if num=="09" else "旁白："
        _, body = body.split(label+"\n",1)
        paragraphs = [p.strip().replace("**","") for p in body.split("\n\n")
                      if p.strip() and not p.lstrip().startswith(">")]
        out[num] = (title,paragraphs)
    if list(out)!=[f"{n:02}" for n in range(1,12)]:
        raise ValueError("需要完整的十一节旁白")
    return out


def recording_edition(script, rough):
    script, rough = dict(script), list(rough)
    for number,old,new in RECORDING_EDITS:
        title, paragraphs = script[number]
        if sum(p.count(old) for p in paragraphs)!=1:
            raise ValueError(f"第 {number} 节旁白修订无法唯一定位")
        match, = (i for i,c in enumerate(rough) if c.text==old)
        cue = rough[match]
        rough[match] = Cue(cue.start,cue.end,new)
        script[number] = title,[p.replace(old,new) for p in paragraphs]
    return script, rough


def check_ch07(cache, paragraphs):
    if hashlib.sha256((cache/"audio.mp3").read_bytes()).hexdigest()!=CH07_SHA:
        raise ValueError("第 07 节音频指纹不匹配；只允许恢复已有试听")
    data = read_json(cache/"timeline.json")
    if (data["duration_seconds"]!=70.920 or
            "".join(s["text"] for s in data["segments"])!=spoken("".join(paragraphs))):
        raise ValueError("第 07 节时间线与录音稿不一致")


def spoken(text):
    for shown,sound in READINGS.items():
        text = text.replace(shown,sound)
    return re.sub(r"(?<=[\u4e00-\u9fff]) +(?=[\u4e00-\u9fff])", "", text)


def billing_units(text):
    return len(text)+sum(unicodedata.name(c,"").startswith("CJK UNIFIED IDEOGRAPH-") for c in text)


def request_spec(number, paragraphs, source, base):
    if number=="09":
        raise ValueError("第 09 节只读复用；不可生成合成请求")
    spec = {k:base[k] for k in ("model","voice_id","speed","pitch","volume","language_boost")}
    spec.update(id=f"narration_ch{number}",segments=[])
    ix = 0
    for paragraph in paragraphs:
        # A thinking beat can fall in the middle of a paragraph. Mark it once for TTS.
        chunks = re.split(r"(?<=留下的是什么？)",paragraph)
        for chunk in filter(None,chunks):
            begin = ix
            matched = ""
            while ix<len(source) and len(matched)<len(chunk):
                matched += source[ix].text
                ix += 1
            if matched!=chunk:
                raise ValueError(f"第 {number} 节画面字幕与口播不一致：{chunk}")
            pause = next((v for s,v in HOLDS.items() if chunk.endswith(s)), .5)
            if ix==len(source):
                pause = 0
            seg = {"id":f"ch{number}_{len(spec['segments'])+1:02}", "text":spoken(chunk),
                   "display_text":chunk,"pause_after":pause,
                   "visual":f"参考已审画面 {source[begin].start/1000:.3f}–{source[ix-1].end/1000:.3f} 秒；配音后按真实停顿对齐。"}
            spec["segments"].append(seg)
    if ix!=len(source):
        raise ValueError(f"第 {number} 节有未使用字幕")
    return spec


def packet_hashes(movie):
    return subprocess.check_output(["ffmpeg","-v","error","-copyts","-i",movie,"-map","0:v:0",
                                    "-map","0:a:0","-c","copy","-f","framehash","-hash","sha256","-"])


def prepare(movie, destination, recording=False):
    if destination.exists():
        raise FileExistsError(f"不会覆盖已存在的交付目录：{destination}")
    rough = track(movie)
    if len(rough)!=129:
        raise ValueError("需要已审的十一节 129 条字幕版")
    script = chapters((ROOT/"narration-v2.md").read_text(encoding="utf-8"))
    if recording:
        script,rough = recording_edition(script,rough)
    captions = refine(rough)
    base = read_json(HERE/"sample_v05.json")
    timeline = read_json(CACHE/"timeline.json")
    if hashlib.sha256((CACHE/"audio.mp3").read_bytes()).hexdigest()!=LOCK_SHA:
        raise ValueError("V05 音频指纹不匹配；请恢复原文件")
    specs, rows, index = {}, [], 0
    for num,(title,paragraphs) in script.items():
        start,joined,target = index,"","".join(paragraphs)
        while len(joined)<len(target) and index<len(rough):
            joined+=rough[index].text
            index+=1
        if joined!=target:
            raise ValueError(f"第 {num} 节与工作稿不一致")
        source = rough[start:index]
        if recording and num=="07":
            check_ch07(CH07_CACHE,paragraphs)
            rows.append(dict(chapter=num,title=title,action="reuse",units=0,estimate_cny="0.00",
                             audio=str((CH07_CACHE/"audio.mp3").relative_to(ROOT)),
                             duration_seconds=70.920,audio_sha256=CH07_SHA))
            continue
        if num=="09":
            expected = [Cue(484000+round(c["start"]*1000),484000+round(c["end"]*1000),c["text"])
                        for c in timeline["cues"]]
            if source!=expected or timeline["duration_seconds"]!=60.264:
                raise ValueError("V05 句级时间线与原声不一致")
            rows.append(dict(chapter=num,title=title,action="reuse",units=0,estimate_cny="0.00",
                             audio=str((CACHE/"audio.mp3").relative_to(ROOT)),
                             duration_seconds=timeline["duration_seconds"],audio_sha256=LOCK_SHA))
            continue
        spec = request_spec(num,paragraphs,source,base)
        payload = build_request(spec)
        units = billing_units(payload["text"])
        specs[num] = spec
        rows.append(dict(chapter=num,title=title,action="prepared_only",units=units,
                         estimate_cny=f"{RATE*units:.4f}", fingerprint=fingerprint(payload)))
    if index!=len(rough):
        raise ValueError("有字幕未归属章节")
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent,prefix="subtitle-work-") as tmp:
        work = Path(tmp)/"ready"
        work.mkdir()
        (work/"requests").mkdir()
        for num,spec in specs.items():
            write_json(work/"requests"/f"ch{num}.json",spec)
        srt = work/"zh-Hans.srt"
        srt.write_text(render_srt([dict(start=c.start/1000,end=c.end/1000,text=c.text)
                                   for c in captions]),encoding="utf-8")
        mp4 = work/"subtitle-review.mp4"
        subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-i",movie,"-i",srt,"-map","0:v:0",
                        "-map","0:a:0","-map","1:s:0","-c:v","copy","-c:a","copy","-c:s","mov_text",
                        "-disposition:s:0","default","-metadata:s:s:0","language=zho","-metadata:s:s:0",
                        "handler_name=中文字幕（配音前细排）","-movflags","+faststart",mp4],check=True)
        if track(mp4)!=captions or packet_hashes(movie)!=packet_hashes(mp4):
            raise ValueError("导出后的字幕、画面或音轨与预期不符")
        units = sum(r["units"] for r in rows)
        manifest = dict(source=movie.name,cues=len(captions),rate_cny_per_10000="3.50",
                        readings=READINGS,units_total=units,estimate_cny=f"{units*RATE:.4f}",chapters=rows)
        if recording:
            if list(specs)!=[n for batch in BATCHES for n in batch]:
                raise ValueError("送录范围与分批清单不符")
            sheet = ["# 全片录音稿", "章名不读。07、09 只复用录音；其余九节沿用已审音色和速度。"
                     "第 07 节的专名保留屏幕拼写，录音读作“布吕阿”和“哈塞”。"]
            for num,(title,paras) in script.items():
                status = "待录" if num in specs else "复用原声，不重录"
                sheet.extend([f"## {num} {title}（{status}）",*paras])
            (work/"全片录音稿.md").write_text("\n\n".join(sheet)+"\n",encoding="utf-8")
            manifest["batches"] = []
            for batch in BATCHES:
                total = sum(r["units"] for r in rows if r["chapter"] in batch)
                manifest["batches"].append(dict(chapters=batch,units=total,estimate_cny=f"{total*RATE:.4f}"))
        write_json(work/"录音清单.json",manifest)
        work.rename(destination)
    print(f"{len(captions)} 条字幕；{len(specs)} 个待录章节共 {units} 计费字符，估算 {RATE*units:.4f} 元。")
    for row in rows:
        print(f"{row['chapter']} {row['title']}：{row['units']} 字符，{row['estimate_cny']} 元")
    print(f"{destination}；仅离线准备，没有调用合成。")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--movie",type=Path,default=MOVIE)
    parser.add_argument("--recording",action="store_true",help="生成试听后的全文录音包，排除已有的 07、09")
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    prepare(args.movie,args.out or HERE/"output"/("recording-v1" if args.recording else "production-v2"),
            recording=args.recording)
