"""Original instrumental score for the approved cut. No samples or network services."""

import argparse
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

from finish_diction import sha
from polish_review import FPS, HERE, SR, bcc, ff, read_json, srt, stream_hash, streams, write_json


BASE = HERE / "output/diction-review-v1"
VOICE = BASE / "全文旁白.wav"
VOICE_SHA = "56aaeecdf5f169005f0b6d1196642f79f98b76b37bab4d020da0bcb73561345a"
MOVIES = ("净画面.mp4", "微信硬字幕.mp4")
TITLE = "格点之间"
BEAT = 60 / 68
AB = (323, 345)
CENTER = math.sqrt(.5)

# Two bars per harmony. The common tones in the voicings stay in place while
# the three-note question and its answer change order and sometimes drop out.
# Bass, inner pair, four possible notes for the upper voice (MIDI numbers).
HARMONY = {
    "D": (50, (57, 64), (66, 69, 71, 64)),
    "G": (43, (59, 66), (69, 66, 62, 64)),
    "Bm": (47, (57, 62), (66, 69, 62, 64)),
    "A": (45, (57, 64), (71, 69, 64, 61)),
    "Em": (52, (55, 62), (66, 64, 67, 62)),
    "F#m": (42, (57, 64), (69, 66, 64, 61)),
}
FORMS = (
    ("D", "G", "Bm", "A", "D", "Em", "G", "A"),
    ("Bm", "G", "D", "A", "Em", "Bm", "G", "A"),
    ("G", "D", "Em", "Bm", "G", "F#m", "Em", "A"),
)
CELLS = (
    ((1, 0), (2.5, 1), (5, 3)), ((.5, 2), (3, 1)), ((1.5, 1), (4, 0), (6, 3)),
    ((2, 0), (5, 1)), ((.5, 0), (3, 1), (5.5, 2)), ((1.5, 2), (4.5, 3)),
    ((1, 1), (3.5, 0), (6, 2)), ((2.5, 3),),
)


def note(midi, length, kind, rng):
    t = np.arange(round(length*SR), dtype=np.float64)/SR
    phase = 2*np.pi*440*2**((midi-69)/12)*t
    if kind == "felt":
        # Short-lived upper partials, a soft hammer and a slightly detuned tine.
        body = (.75*np.sin(phase) + .25*np.sin(phase*1.0011) +
                .22*np.exp(-t/.78)*np.sin(phase*2.001) +
                .085*np.exp(-t/.33)*np.sin(phase*3.004))
        envelope = (1-np.exp(-t/.024))**2 * (.72*np.exp(-t/.72)+.28*np.exp(-t/2.1))
        release = .40
    else:
        body = (.62*np.sin(phase) + .33*np.sin(phase*.9992) +
                .12*np.sin(2*phase + .22*np.sin(2*np.pi*.31*t)))
        envelope = (1-np.exp(-t/.63))**2 * (.85+.15*np.cos(2*np.pi*.15*t+rng.uniform(0, 2*np.pi)))
        release = 1.45
    tail = np.sin(.5*np.pi*np.clip((length-t)/release, 0, 1))**2
    return (body*envelope*tail).astype("f4")


def compose(n):
    out = np.zeros((n, 2), dtype="f4")
    rng = np.random.default_rng(132213)

    def play(sec, midi, length, kind, amplitude, pan):
        start = round(sec*SR)
        if start >= n:
            return
        data = note(midi, length, kind, rng)[:n-start]
        angle = (pan+1)*np.pi/4
        amp = amplitude*rng.uniform(.94, 1.05)
        # Slightly different first reflections; no diffuse wash over speech.
        for channel, pos in enumerate((np.cos(angle), np.sin(angle))):
            out[start:start+len(data), channel] += data*(amp*pos)
            delay = round((.047 if channel == 0 else .071)*SR)
            count = min(len(data), n-start-delay)
            if count > 0:
                out[start+delay:start+delay+count, channel] += data[:count]*(amp*.075)

    for phrase in range(89):
        sec = .65+8*BEAT*phrase
        if sec >= n/SR:
            break
        i, cycle = phrase % 8, phrase // 8
        proof = 229.5 <= sec < 593.3
        form = FORMS[(cycle % 3) if proof else (cycle % 2)]
        chord = form[i] if phrase < 87 else ("G", "A")[phrase-87]
        bass, inner, top = HARMONY[chord]
        play(sec, bass, 5.9, "air", .20 if proof else .25, -.08)
        play(sec+.11, inner[0], 5.4, "air", .13, .25)
        play(sec+.18, inner[1], 4.8, "air", .085, -.30)
        cell = CELLS[(i+(2 if cycle % 3 == 1 else 0)) % 8]
        if proof:
            cell = cell[:1] if i % 3 != 1 else cell[:2]
        for k, (off, idx) in enumerate(cell):
            play(sec+off*BEAT+rng.uniform(-.026, .026), top[idx], 3.75,
                 "felt", (.40 if proof else .50)*(1-.09*k), -.19 if k % 2 == 0 else .17)
        if not proof and i in (0, 4, 6):
            play(sec+6.55*BEAT, inner[0], 2.65, "felt", .27, .27)
    # Resolve to D at the end of the last sentence; let the credits carry the decay.
    for off, midi, dur, kind, amp, pan in (
        (0, 50, 6.8, "air", .29, -.08), (.11, 57, 6.3, "air", .13, .22),
        (.18, 64, 6., "air", .11, -.26), (.85, 66, 4.8, "felt", .52, -.16),
        (2.12, 64, 4.5, "felt", .42, .13), (3.7, 62, 4.7, "felt", .52, -.06),
    ):
        play(629.5+off, midi, dur, kind, amp, pan)
    return out


def read_voice():
    if sha(VOICE) != VOICE_SHA:
        raise ValueError("需要两处读音补录后的审核版 WAV")
    with wave.open(str(VOICE), "rb") as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (SR, 1, 2):
            raise ValueError("旁白格式不符")
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")


def stereo_wav(path, data):
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, SR, 0, "NONE", "uncompressed"))
        for a in range(0, len(data), SR*8):
            block = data[a:a+SR*8]
            if np.max(abs(block)) >= 1:
                raise ValueError("混音削波，未写出")
            w.writeframes(np.rint(block*32768).astype("<i2").tobytes())


def automate(bed, voice, hold):
    step = SR//20
    v = voice[:len(voice)//step*step].reshape(-1, step).astype("f4")/32768
    rms = np.sqrt(np.mean(v*v, axis=1))
    busy = maximum_filter1d(np.clip((rms-.008)/.035, 0, 1), size=19)
    gains = -3.6*gaussian_filter1d(busy, sigma=4)
    t = (np.arange(len(gains))+.5)*step/SR
    for a in range(0, len(bed), 8*SR):
        b = min(a+8*SR, len(bed))
        sec = np.arange(a, b)/SR
        gain = 10**(np.interp(sec, t, gains)/20)
        # Keep the physical half-second of space in the S4 explanation.
        room = np.maximum((hold[0]/SR-sec)/1.1, (sec-hold[1]/SR)/1.3)
        fade = np.minimum.reduce([np.clip(sec/3.2, 0, 1), np.clip((len(bed)/SR-sec)/3.8, 0, 1),
                                  np.clip(room, 0, 1)])
        bed[a:b] *= (gain*np.sin(np.pi/2*fade)**2)[:, None]


def meter(path):
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
                          "-map", "0:a:0", "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"],
                         check=True, capture_output=True, text=True).stderr.split("Summary:")[-1]
    return {key: float(re.search(label+r":\s+(-?[\d.]+)", log)[1])
            for key, label in (("LUFS", r"\bI"), ("dBTP", "Peak"))}


def speech_margin(voice, bed):
    # Compare the mid-panned speech and the stereo bed in overlapping 400 ms
    # windows. Do not count the silent tail, or gaps between syllables, as speech.
    hop = SR//10
    n = len(voice)//hop
    v = np.empty(n)
    m = np.empty(n)
    for i in range(0, n, 80):
        j = min(n, i+80)
        x = voice[i*hop:j*hop].reshape(-1, hop).astype("f4") * (CENTER/32768)
        y = bed[i*hop:j*hop].reshape(-1, hop, 2)
        v[i:j], m[i:j] = (x*x).mean(axis=1), (y*y).mean(axis=(1, 2))
    v, m = (np.convolve(arr, np.ones(4)/4, mode="valid") for arr in (v, m))
    valid = v > .5*10**(-32/10)
    return np.percentile(10*np.log10(v[valid]/np.maximum(1e-12, m[valid])), [0, 10, 50])


def ab_clip(source, voice, mix, temp, dest):
    a, b = AB
    first = voice[a*SR:b*SR].astype("f4")*(CENTER/32768)
    second = mix[a*SR:b*SR]
    stereo_wav(temp/"ab.wav", np.concatenate([np.column_stack((first, first)), second]))
    ff("-ss", a, "-t", b-a, "-i", source, "-i", temp/"ab.wav", "-filter_complex",
       "[0:v]split[p][q];[p][q]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-map", "1:a:0",
       "-c:v", "libx264", "-preset", "veryfast", "-crf", 17, "-c:a", "aac", "-b:a", "192k",
       "-movflags", "+faststart", dest)
    video, audio = streams(dest)
    if int(video["nb_frames"]) != 2*(b-a)*FPS or abs(float(audio["duration"])-2*(b-a)) > .001:
        raise ValueError("试听片长度不符")


def deliver(out):
    if out.exists():
        raise FileExistsError(f"不覆盖已有交付：{out}")
    v = read_voice()
    info = read_json(BASE/"验收.json")
    pause = read_json(HERE/"output/pickup-review-v1/验收.json")
    hold = tuple(pause[k] for k in ("voice_end_sample", "resume_sample"))
    cues = srt(BASE/"zh-Hans.srt")
    if (len(v)*FPS != info["frames"]*SR or len(cues) != 186 or bcc(cues) != read_json(BASE/"zh-Hans.bcc")
        or hold[1]-hold[0] != SR//2 or max(abs(v[slice(*hold)].astype(int))) > 96):
        raise ValueError("底片字幕、时长或留白与当前版本不符")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        temp = Path(td).resolve()
        ready = temp/"ready"
        ready.mkdir()
        bed = compose(len(v))
        automate(bed, v, hold)
        bed *= .72/np.max(abs(bed))
        stereo_wav(temp/"score.wav", bed)
        voice_meter, initial = meter(VOICE), meter(temp/"score.wav")
        margins = speech_margin(v, bed)
        trim = min(voice_meter["LUFS"]-19.5-initial["LUFS"], margins[1]-16.0, margins[0]-10.0)
        bed *= 10**(trim/20)
        margins = speech_margin(v, bed)
        if np.any(bed[slice(*hold)]) or margins[0] < 9.99 or margins[1] < 15.99:
            raise ValueError("关键停顿或讲话声部余量不符")
        stereo_wav(temp/"bed.wav", bed)
        stem = ready/f"{TITLE}-配乐分轨.flac"
        ff("-i", temp/"bed.wav", "-c:a", "flac", "-metadata", f"title={TITLE}", stem)
        bed_meter = meter(stem)
        for a in range(0, len(v), SR*8):
            b = min(a+SR*8, len(v))
            bed[a:b] += v[a:b, None].astype("f4")*(CENTER/32768)
        stereo_wav(temp/"mix.wav", bed)
        ff("-i", temp/"mix.wav", "-c:a", "aac", "-b:a", "192k", temp/"audio.m4a")
        mix_meter = meter(temp/"audio.m4a")
        if abs(mix_meter["LUFS"]-voice_meter["LUFS"]) > .6 or mix_meter["dBTP"] > -1:
            raise ValueError("编码后混音响度或真峰值超出界限")
        for name in MOVIES:
            path = ready/name
            ff("-i", BASE/name, "-i", temp/"audio.m4a", "-map", "0:v:0", "-map", "1:a:0",
               "-c", "copy", "-movflags", "+faststart", path)
            video, audio = streams(path)
            if (int(video["nb_frames"]) != info["frames"] or audio["channels"] != 2 or
                any(float(s["start_time"]) != 0 or abs(float(s["duration"])-len(v)/SR) > .001
                    for s in (video, audio)) or stream_hash(path, "v") != stream_hash(BASE/name, "v")
                or stream_hash(path, "a") != stream_hash(temp/"audio.m4a", "a")):
                raise ValueError(f"封装后画面或音轨不符：{name}")
        for suffix in ("srt", "bcc"):
            name = f"zh-Hans.{suffix}"
            shutil.copyfile(BASE/name, ready/name)
            if sha(BASE/name) != sha(ready/name):
                raise ValueError("外挂字幕不应改变")
        ab_clip(BASE/MOVIES[1], v, bed, temp, ready/"原声与配乐对照.mp4")
        write_json(ready/"验收.json", dict(title=TITLE, bpm=68, original_synthesis=True, paid_calls=0,
                   voice_sha256=VOICE_SHA, frames=info["frames"], duration_seconds=len(v)/SR, cues=len(cues),
                   unchanged_video_streams=list(MOVIES), identical_caption_files=True, hold_samples=hold,
                   unmixed_voice=voice_meter, music_stem=bed_meter, encoded_mix=mix_meter,
                   speech_above_music_db=dict(zip(("min", "p10", "median"), map(float, margins))),
                   ab_source_seconds=AB, ab_order=["dry", "mix"]))
        ready.rename(out)
    print(f"{out}: {len(v)/SR:.3f} s; voice {voice_meter}, bed {bed_meter}, mix {mix_meter}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE/"output/music-review-v1")
    deliver(parser.parse_args().out.resolve())
