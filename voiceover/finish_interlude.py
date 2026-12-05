"""Louder v1 score and a music-only S4 interlude. All inputs are local."""

import argparse
from pathlib import Path
import sys
import tempfile

import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter1d

from finish_diction import sha
from polish_review import (Cue, FPS, HERE, SR, bcc, ff, read_json, srt, stream_hash,
                           streams, verify_burn, wav, write_json)
from prepare_timing import render_srt
from score_music import CENTER, MOVIES, TITLE, meter, note, read_voice, speech_margin, stereo_wav

sys.path.insert(0, str(HERE.parent/"动画"))
from s4_interlude import ARRIVALS, SECONDS, WORDS, render


BASE = HERE/"output/music-review-v1"
CUT = 323
GOPS = ((7723, 7973), (7750, 8000))
STEM = f"{TITLE}-配乐分轨.flac"
STEM_SHA = "68e48be42e7d21ca75acfef57eae404bd9b195bde6a2df736e11a03003bee6ab"


def retime(cues):
    t, delta = CUT*1000, SECONDS*1000
    if any(c.start < t < c.end for c in cues):
        raise ValueError("剪点落入字幕中间")
    return [Cue(c.start+delta, c.end+delta, c.text) if c.start >= t else c for c in cues]


def raised_bed(voice, bed):
    # Keep the new level at +9 dB normally. Protect soft spoken words without
    # ever lowering the old music bed to less than twice its previous amplitude.
    hop = SR//10
    n = len(voice)//hop
    power = np.empty((2, n))
    for i in range(0, n, 80):
        j = min(i+80, n)
        x = voice[i*hop:j*hop].astype("f4").reshape(-1, hop)*(CENTER/32768)
        y = bed[i*hop:j*hop].reshape(-1, hop, 2)
        power[:, i:j] = (x*x).mean(1), (y*y).mean((1, 2))
    v, m = (np.convolve(p, np.ones(4)/4, mode="valid") for p in power)
    margin = 10*np.log10(np.maximum(v, 1e-12)/np.maximum(m, 1e-12))
    db = np.where(v > .5*10**(-32/10), np.clip(margin-7, 6.1, 9), 9)
    db = gaussian_filter1d(minimum_filter1d(db, 15), 1.5)
    t = (np.arange(len(db)) + 2)*hop
    for i in range(0, len(bed), SR*8):
        j = min(i+SR*8, len(bed))
        bed[i:j] *= (10**(np.interp(np.arange(i, j), t, db)/20))[:, None]
    return tuple(map(float, (db.min(), np.median(db), db.max())))


def bridge(bed, temp):
    n, at = SECONDS*SR, CUT*SR
    music = np.zeros((n, 2), dtype="f4")
    rng = np.random.default_rng(3241)
    # F#m7 is already sounding at this cut. Four felt notes land on the four
    # nodes; the final C# rings over A and E before returning to the original bed.
    events = [(0, 42, 6.9, "air", .23, -.12), (.13, 57, 7.3, "air", .16, .22),
              (.23, 64, 6.4, "air", .12, -.28), (4.30, 49, 3.55, "air", .13, .06)]
    events += [(t, pitch, length, "felt", level, pan) for t, pitch, length, level, pan in
               zip(ARRIVALS, (64, 66, 69, 73), (2.8, 3.3, 3.2, 2.45),
                   (.44, .48, .52, .46), (-.21, -.10, .13, .20))]
    for sec, pitch, length, kind, level, pan in events:
        a = round(sec*SR)
        wave = note(pitch, length, kind, rng)
        angle = (pan+1)*np.pi/4
        music[a:a+len(wave)] += wave[:, None]*np.array([np.cos(angle), np.sin(angle)])*level
    stereo_wav(temp/"phrase.wav", music)
    music *= 10**((-27.8-meter(temp/"phrase.wav")["LUFS"])/20)
    # Splice only inside the new interval. At either boundary the original
    # FLAC continues with its own samples and its original phase.
    blend = round(1.05*SR)
    f = np.linspace(0, np.pi/2, blend, dtype="f4")[:, None]
    music[:blend] = bed[at:at+blend]*np.cos(f)**2 + music[:blend]*np.sin(f)**2
    music[-blend:] = music[-blend:]*np.cos(f)**2 + bed[at-blend:at]*np.sin(f)**2
    stereo_wav(temp/"interlude.wav", music)
    return music, meter(temp/"interlude.wav")


def soundtrack(work, temp):
    old = read_voice()
    at = CUT*SR
    if np.any(old[at-320:at+320]) or sha(BASE/STEM) != STEM_SHA:
        raise ValueError("需要上版配乐分轨与 5:23 的静音剪点")
    bed = np.frombuffer(ff("-i", BASE/STEM, "-f", "f32le", "-"), "<f4").reshape(-1, 2).copy()
    if len(bed) != len(old):
        raise ValueError("旧配乐长度不符")
    gain = raised_bed(old, bed)
    phrase, bridge_meter = bridge(bed, temp)
    v = np.concatenate((old[:at], np.zeros(SECONDS*SR, "<i2"), old[at:]))
    full = np.concatenate((bed[:at], phrase, bed[at:]))
    del bed
    pause = read_json(BASE/"验收.json")["hold_samples"]
    if np.any(full[pause[0]+SECONDS*SR:pause[1]+SECONDS*SR]):
        raise ValueError("之前审定的半秒未留白")
    margins = speech_margin(v, full)
    stereo_wav(temp/"stem.wav", full)
    wav(work/"全文旁白.wav", v)
    ff("-i", temp/"stem.wav", "-c:a", "flac", "-metadata", f"title={TITLE}", work/STEM)
    for i in range(0, len(v), 8*SR):
        j = min(len(v), i+8*SR)
        full[i:j] += v[i:j, None].astype("f4")*(CENTER/32768)
    stereo_wav(temp/"mix.wav", full)
    ff("-i", temp/"mix.wav", "-c:a", "aac", "-b:a", "192k", temp/"audio.m4a")
    mixed = meter(temp/"audio.m4a")
    if min(gain) < 6.02 or margins[1] < 9 or mixed["dBTP"] > -1 or abs(mixed["LUFS"]+22.4) > 1:
        raise ValueError(f"混音验收失败：{margins}，{mixed}")
    return dict(normal_gain_db=dict(zip(("min", "median", "max"), gain)),
                music_only=bridge_meter, speech_margin_db=dict(zip(("min", "p10", "median"), margins)),
                mix=mixed, score=meter(work/STEM))


def splice_picture(src, bounds, insert, temp, audio, dest):
    temp.mkdir()
    lo, hi = bounds
    ff("-i", src, "-map", "0:v:0", "-c:v", "copy", "-f", "segment", "-segment_frames",
       f"{lo},{hi}", "-reset_timestamps", 1, temp/"src%d.mp4")
    if int(streams(temp/"src1.mp4")[0]["nb_frames"]) != hi-lo:
        raise ValueError("源关键帧不匹配")
    n = CUT*FPS-lo
    graph = (f"[0:v]split[l][r];[l]trim=end_frame={n},setpts=PTS-STARTPTS,setsar=1[a];"
             f"[r]trim=start_frame={n},setpts=PTS-STARTPTS,setsar=1[c];"
             "[1:v]setpts=PTS-STARTPTS,setsar=1[b];[a][b][c]concat=n=3:v=1:a=0[out]")
    ff("-i", temp/"src1.mp4", "-i", insert, "-filter_complex", graph, "-map", "[out]",
       "-c:v", "libx264", "-crf", 15, "-preset", "veryfast", "-pix_fmt", "yuv420p", temp/"patch.mp4")
    listing = temp/"pic.ffconcat"
    listing.write_text(f"ffconcat version 1.0\nfile src0.mp4\nduration {lo/FPS:.9f}\n"
                       f"file patch.mp4\nduration {(hi-lo)/FPS+SECONDS:.9f}\nfile src2.mp4\n", encoding="ascii")
    ff("-f", "concat", "-safe", 1, "-i", listing, "-i", audio, "-map", "0:v", "-map", "1:a",
       "-c", "copy", "-movflags", "+faststart", dest)
    video, sound = streams(dest)
    total = int(streams(src)[0]["nb_frames"])+SECONDS*FPS
    if (int(video["nb_frames"]) != total or video["r_frame_rate"] != "24/1" or
        any(float(s["start_time"]) != 0 or abs(float(s["duration"])-total/FPS) > .001 for s in (video, sound))
        or stream_hash(dest, "a") != stream_hash(audio, "a")):
        raise ValueError("音画起止或编码轨道不符")


def guard_frames(src, dest):
    # Across both joins, compare all neighboring pictures to the old shot.
    def gray(path, start, length):
        return np.frombuffer(ff("-ss", start, "-i", path, "-t", length, "-map", "0:v",
                                "-vf", "scale=320:180,format=gray", "-f", "rawvideo", "-"),
                             dtype="u1").reshape(-1, 180, 320)
    for t, shift, length in ((CUT-2, 0, 2), (CUT, SECONDS, 3), (468, SECONDS, 1)):
        old, new = gray(src, t, length), gray(dest, t+shift, length)
        if np.abs(old.astype(int)-new).mean(axis=(1, 2)).max() > .55:
            raise ValueError("新镜头附近或 V05 有画面错位")
    insert = gray(dest, CUT, SECONDS)
    if insert[:, 161:, :].max() > 45:
        raise ValueError("静观期间仍有字幕")


def deliver(out):
    if out.exists():
        raise FileExistsError(f"不覆盖已有交付：{out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        temp = Path(td).resolve()
        work = temp/"ready"
        work.mkdir()
        report = soundtrack(work, temp)
        cues = retime(srt(BASE/"zh-Hans.srt"))
        if len(cues) != 186:
            raise ValueError("原字幕版本不符")
        sub = work/"zh-Hans.srt"
        sub.write_text(render_srt([dict(start=c.start/1000, end=c.end/1000, text=c.text) for c in cues]),
                       encoding="utf-8")
        write_json(work/"zh-Hans.bcc", bcc(cues))
        if srt(sub) != cues or read_json(work/"zh-Hans.bcc") != bcc(cues):
            raise ValueError("外挂时间轴不符")
        ff("-ss", CUT, "-i", BASE/MOVIES[0], "-frames:v", 1, temp/"plate.png")
        insert = render(temp/"plate.png", temp/"manim")
        if int(streams(insert)[0]["nb_frames"]) != SECONDS*FPS:
            raise ValueError("S4 镜头帧数不符")
        for i, (name, bounds) in enumerate(zip(MOVIES, GOPS)):
            splice_picture(BASE/name, bounds, insert, temp/f"track{i}", temp/"audio.m4a", work/name)
            guard_frames(BASE/name, work/name)
        verify_burn(work/MOVIES[0], work/MOVIES[1], cues)
        preview = work/"0523金色路径-局部回放.mp4"
        ff("-ss", 317.5, "-i", work/MOVIES[1], "-t", 22, "-map", "0:v", "-map", "0:a",
           "-c:v", "libx264", "-crf", 16, "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", preview)
        if int(streams(preview)[0]["nb_frames"]) != 22*FPS:
            raise ValueError("局部回放长度不符")
        write_json(work/"验收.json", dict(**report, added_seconds=SECONDS, start=CUT, stop=CUT+SECONDS,
                   path=WORDS, clip_start=317.5, fps=FPS, duration=float(streams(work/MOVIES[0])[0]["duration"]),
                   subtitle_count=len(cues), hard_cues_checked=len(cues), previous_score_sha256=STEM_SHA,
                   paid_calls=0, voice_unchanged_outside_insert=True))
        work.rename(out)
    print(f"{out}: 5:23–5:31; {report}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE/"output/music-review-v2")
    deliver(parser.parse_args().out.resolve())
