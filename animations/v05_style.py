"""One original style study: the last two paragraphs of the approved V05 audio."""

import argparse
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from manim import (
    LEFT, RIGHT, UP, Circle, Create, DashedLine, Dot, FadeIn, FadeOut,
    GrowFromEdge, Indicate, LaggedStart, Line, MathTex, Rectangle, Scene,
    ReplacementTransform, Text, TransformFromCopy, VGroup, config, tempconfig,
)
from PIL import Image, ImageDraw, ImageFont

from v05_assets import AUDIO, HERE, W, WIRES, timeline


FPS = 30
BG, PAPER, QUIET, GRID = "#0B1013", "#F4F2E9", "#9BAFB5", "#385058"
ROW, COL, NW, SE = "#7AD2EF", "#EBA7C9", "#94E4C2", "#F3CC73"
X, Y, S = -2.65, 2.17, 1.02


def pos(x, y):
    return np.array([x, y, 0.0])


def where(row, col):
    return pos(X + (col - .5) * S, Y - (row - .5) * S)


def tex(s, size=38, color=PAPER):
    return MathTex(s, font_size=size, color=color)


def region(row, col, rows, cols, color, alpha):
    return (Rectangle(width=cols*S, height=rows*S, stroke_color=color,
                      stroke_width=2.2, fill_color=color, fill_opacity=alpha)
            .move_to(where(row + (rows-1)/2, col + (cols-1)/2)).set_z_index(-2))


def period():
    data = timeline()
    begin = next(s["speech_start"] for s in data["segments"] if s["id"] == "inclusion_exclusion")
    return begin, data["duration_seconds"]


def board():
    grid, cuts = VGroup(), VGroup()
    for k in range(5):
        grid.add(Line(pos(X+k*S, Y), pos(X+k*S, Y-4*S), color=GRID, stroke_width=1.7),
                 Line(pos(X, Y-k*S), pos(X+4*S, Y-k*S), color=GRID, stroke_width=1.7))
    for i in range(1, 5):
        grid.add(tex(str(i), 33, QUIET).move_to(pos(where(1, i)[0], Y+.27)),
                 tex(str(i), 33, QUIET).move_to(pos(X-.33, where(i, 1)[1])))
    for a, b in ((pos(X+2*S, Y+.09), pos(X+2*S, Y-4*S-.09)),
                 (pos(X-.10, Y-2*S), pos(X+4*S+.10, Y-2*S))):
        cuts.add(DashedLine(a, b, color="#A9BCC1", dash_length=.095, stroke_width=2.1))
    cuts.add(tex("q=2", 32).move_to(pos(X+2*S, Y+.88)),
             tex("p=2", 32).move_to(pos(X+4*S+.59, Y-2*S)))
    dots = VGroup(*[Dot(where(row, i), radius=.145, color=color, stroke_width=1.25,
                        stroke_color="#CDD9D5").set_z_index(2)
                    for i, (row, color) in enumerate(zip(W, WIRES), 1)])
    return grid, dots, cuts


def perm_label():
    perm = VGroup(tex("w=", 48), *[tex(str(v), 48, c).set_stroke(color=c, width=.7)
                                   for v, c in zip(W, WIRES)])
    return perm.arrange(RIGHT, buff=.09).move_to(pos(-4.91, 2.94))


class ColorStudy(Scene):
    label_font, label_weight = "Hiragino Sans GB", "NORMAL"
    full_track = False
    caption_lift = 0

    def introduce(self, go, time, perm, dots, cuts):
        self.add(cuts)

    def construct(self):
        self.camera.background_color = BG
        time = timeline()
        begin, end = period()
        if self.full_track:
            begin = 0
        fps = config.frame_rate
        cursor = 0

        def label(s, size=29, color=PAPER):
            return Text(s, font=self.label_font, weight=self.label_weight,
                        font_size=size, color=color)

        def go(t, *animations, length=.52):
            nonlocal cursor
            idx = round((t - begin) * fps)
            if idx < cursor:
                raise ValueError(f"Overlap at source time {t}")
            if idx > cursor:
                self.wait((idx - cursor + 1e-6) / fps, frozen_frame=True)
            count = round((t + length - begin) * fps) - idx
            self.play(*animations, run_time=(count - 1e-6) / fps)
            cursor = idx + count

        perm = perm_label()
        rule, dots, cuts = board()
        self.add(perm)
        self.add(rule, *dots)
        self.introduce(go, time, perm, dots, cuts)

        # The bottom expression is built from the geometry, not preprinted in a panel.
        begin_count = time["segments"][4]["speech_start"]
        lift = self.caption_lift
        formula_lift = lift * .74
        xs = (-2.76, -1.44, -.12, 1.23, 2.83)
        terms, gloss = [], []
        for x, sym, name, color in zip(xs, ("4", "-2", "-2", "+1", "=1"),
                                      ("全部", "上两行", "左两列", "左上", "右下"),
                                      (PAPER, ROW, COL, NW, SE)):
            terms.append(tex(sym, 56 if self.full_track else 66, color).move_to(pos(x, -2.77+formula_lift)))
            gloss.append(label(name, 22, color).move_to(pos(x, -3.41+lift)))
        go(begin_count + .15, TransformFromCopy(VGroup(*dots), terms[0]), FadeIn(gloss[0]),
           length=.84)

        rows = region(1, 1, 2, 4, ROW, .18)
        cols = region(1, 1, 4, 2, COL, .16)
        nw = region(1, 1, 2, 2, NW, .22).set_z_index(-1)
        se = region(3, 3, 2, 2, SE, .19)
        row_ids = [i for i, row in enumerate(W) if row <= 2]
        col_ids = list(range(2))
        shared, = sorted(set(row_ids) & set(col_ids))

        def slash(i, dx, color):
            c, d = dots[i].get_center(), pos(dx, .24)
            return Line(c-d, c+d, color=color, stroke_width=4.4).set_z_index(4)

        rm = {i: slash(i, .24, ROW) for i in row_ids}
        cm = {i: slash(i, -.24, COL) for i in col_ids}

        def flag(words, x, y, color):
            return label(words, 34, color).move_to(pos(x, y))

        row_note = flag("删去上方两行", 4.02, 1.39, ROW)
        row_tail = Line(pos(X+4*S+.09, 1.38), row_note.get_left()+LEFT*.19,
                        color=ROW, stroke_width=1.6)
        go(time["cues"][5]["start"], GrowFromEdge(rows, UP), Create(row_tail), FadeIn(row_note),
           length=.73)
        go(41.64, *[Create(m) for m in rm.values()], length=.33)
        go(42.00, TransformFromCopy(VGroup(*[dots[i] for i in row_ids]), terms[1],
                                    path_arc=.20), FadeIn(gloss[1]), length=.73)

        col_note = flag("删去左边两列", -5.09, -.87, COL)
        col_tail = Line(col_note.get_right()+RIGHT*.1, pos(X-.09, -.87),
                        color=COL, stroke_width=1.6)
        go(43.73, FadeOut(row_note), FadeOut(row_tail), GrowFromEdge(cols, LEFT),
           Create(col_tail), FadeIn(col_note), length=.76)
        go(45.57, *[Create(m) for m in cm.values()], length=.34)
        go(45.97, TransformFromCopy(VGroup(*[dots[i] for i in col_ids]), terms[2],
                                    path_arc=-.20), FadeIn(gloss[2]), length=.72)

        # Magnify a copy, preserving both identity colour and subtraction strokes.
        c = dots[shared].get_center()
        halo = Circle(radius=.39, stroke_width=2.6, color=NW).move_to(c).set_z_index(5)
        small = VGroup(dots[shared], rm[shared], cm[shared], halo)
        large = small.copy().scale(2.42).move_to(pos(4.02, .68))
        inset_label = flag("左上点 · 放大", 4.02, 2.10, NW)
        twice = label("这个点扣了两次", 29).move_to(pos(4.02, -.77))
        once = label("补一次，净扣一次", 29, NW).move_to(twice)
        go(47.65, FadeOut(col_note), FadeOut(col_tail), FadeIn(nw), Create(halo), length=.43)
        go(48.10, TransformFromCopy(small, large, path_arc=-.24), FadeIn(inset_label),
           length=.84)
        go(49.24, FadeIn(twice), length=.34)
        go(50.64, FadeOut(cm[shared]), FadeOut(large[2]), FadeOut(twice), FadeIn(once),
           TransformFromCopy(halo, terms[3], path_arc=.25), FadeIn(gloss[3]), length=.68)

        stay = VGroup(large[0], large[1], large[3], inset_label, once)
        final_start = time["segments"][-1]["speech_start"]
        go(final_start, FadeOut(stay), FadeOut(halo), FadeOut(rows), FadeOut(cols),
           *[FadeOut(m) for m in rm.values()], *[FadeOut(cm[i]) for i in col_ids if i != shared],
           FadeIn(se), length=.65)
        rank = tex(r"R_w(2,2)=1", 45, NW).move_to(pos(-4.95, 1.18))
        pairing = tex(r"F_{a,b}(w)=1", 45, SE).move_to(pos(4.03, -.98))
        rank_note = label("左上点数", 24, NW).next_to(rank, UP, buff=.19)
        pair_note = label("右下点数", 24, SE).next_to(pairing, UP, buff=.19)
        weights = tex(r"a=b=(0,0,1,1)", 31, QUIET).next_to(pairing, -UP, buff=.26)
        go(53.91, FadeIn(rank_note), FadeIn(rank), FadeIn(pair_note), FadeIn(weights),
           length=.47)
        se_id, = [i for i, v in enumerate(W) if i >= 2 and v > 2]
        go(54.43, TransformFromCopy(dots[se_id], terms[4]), FadeIn(gloss[4]),
           FadeIn(pairing), length=.68)
        go(55.47, LaggedStart(*[Indicate(terms[i], color=c, scale_factor=1.16)
                                for i, c in enumerate((PAPER, ROW, COL))], lag_ratio=.67),
           length=1.41)
        go(57.37, Indicate(terms[3], color=NW, scale_factor=1.16), length=.50)
        go(58.37, Indicate(terms[4], color=SE, scale_factor=1.14), length=.36)
        general = VGroup(*[tex(s, 48 if self.full_track else 52, c) for s, c in zip(
            ("n", "-p", "-q", r"+R_w(p,q)", r"=F_{a,b}(w)"), (PAPER, ROW, COL, NW, SE))])
        general.arrange(RIGHT, buff=.16).move_to(pos(0, -2.78+formula_lift))
        step_weights = tex(r"a_i=\mathbf{1}_{i>q},\quad b_j=\mathbf{1}_{j>p}",
                           32, QUIET).move_to(pos(0, -3.47+lift))
        go(58.80, *[ReplacementTransform(a, b) for a, b in zip(terms, general)],
           *[FadeOut(g) for g in gloss], FadeIn(step_weights), length=.53)
        self.wait((math.ceil((end-begin)*fps) - cursor + 1e-6)/fps, frozen_frame=True)


def sampled_pcm(path, *filters):
    data = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-map",
                                   "0:a:0", *filters, "-f", "f32le", "-"])
    return np.frombuffer(data, dtype="<f4")


def compare_frame(movie, t, size=(854, 480)):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(movie),
                                  "-an", "-frames:v", "1", "-vf", f"scale={size[0]}:{size[1]}",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    return Image.frombytes("RGB", size, raw)


def font_comparison(baseline, trial, t):
    # Two native-resolution details from the same frame: callout and smaller equation labels.
    sheet = Image.new("RGB", (1016, 564), BG)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 22)
    for x, title, movie in ((16, "原版 · Hiragino Sans GB", baseline),
                            (520, "宋体 · Songti SC Bold", trial)):
        frame = compare_frame(movie, t, (1280, 720))
        draw.text((x, 12), title, fill=PAPER, font=font)
        sheet.paste(frame.crop((752, 140, 1232, 468)), (x, 56))
        sheet.paste(frame.crop((355, 558, 835, 707)), (x, 394))
    draw.line((508, 18, 508, 546), fill=GRID)
    return sheet


def render(songti=False):
    import json

    begin, end = period()
    trim = f"atrim=start_sample={round(32000*begin)}:end_sample={round(32000*end)},asetpts=PTS-STARTPTS"
    out = HERE / "output"
    out.mkdir(exist_ok=True)
    stem = "V05-songti-study" if songti else "V05-color-study"
    name = stem
    index = 1
    while (out/f"{name}.mp4").exists() or (out/f"{name}.png").exists():
        index += 1
        name = f"{stem}-v{index:02}"
    scratch = HERE / "tmp"
    scratch.mkdir(exist_ok=True)
    os.environ.setdefault("XDG_CACHE_HOME", str(scratch/"cache"))
    os.environ.setdefault("TEXMFVAR", str(scratch/"texmf-var"))
    with tempfile.TemporaryDirectory(dir=scratch, prefix="style-") as tmp:
        with tempconfig({"media_dir": tmp, "renderer": "cairo", "pixel_width": 1280,
                         "pixel_height": 720, "frame_rate": FPS, "disable_caching": True,
                         "progress_bar": "none", "verbosity": "WARNING",
                         "notify_outdated_version": False}):
            scene = ColorStudy()
            if songti:
                scene.label_font, scene.label_weight = "Songti SC", "BOLD"
            scene.render()
            silent = scene.renderer.file_writer.movie_file_path
        ready = Path(tmp)/"study.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-i", str(silent),
                        "-i", str(AUDIO), "-map", "0:v:0", "-map", "1:a:0", "-af", trim,
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-map_metadata", "1",
                        "-movflags", "+faststart+use_metadata_tags", str(ready)], check=True)
        probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-of", "json",
                                                    "-show_streams", str(ready)]))
        video, audio = probe["streams"]
        assert (video["width"], video["height"], int(video["nb_frames"])) == (
            1280, 720, math.ceil((end-begin)*FPS))
        assert abs(float(video["duration"])-(end-begin)) < 1/FPS
        assert audio["sample_rate"] == "32000" and abs(float(audio["start_time"])) < .001
        x, y = sampled_pcm(AUDIO, "-af", trim), sampled_pcm(ready)
        assert abs(len(x)-len(y)) <= 1024
        correlation = np.corrcoef(x, y[:len(x)])[0, 1]
        assert correlation > .995, correlation
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(ready), "-f", "null", "-"],
                       check=True)
        movie = out/f"{name}.mp4"
        with movie.open("xb") as dst, ready.open("rb") as src:
            shutil.copyfileobj(src, dst)
        old = out/("V05-color-study-v02.mp4" if songti else "V05-review-480p15.mp4")
        if old.is_file() and songti:
            with (out/f"{name}.png").open("xb") as dest:
                font_comparison(old, movie, 49.94-begin).save(dest, format="PNG")
        elif old.is_file():
            sheet = Image.new("RGB", (1708, 530), BG)
            draw = ImageDraw.Draw(sheet)
            font = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 23)
            for offset, caption, frame in (
                (0, "原样片   /   49.94 秒", compare_frame(old, 49.94)),
                (854, "风格试镜   /   同一句旁白", compare_frame(movie, 49.94-begin)),
            ):
                draw.text((offset+24, 10), caption, fill=PAPER, font=font)
                sheet.paste(frame, (offset, 50))
            with (out/f"{name}.png").open("xb") as dest:
                sheet.save(dest, format="PNG")
        print(f"{movie} | {video['nb_frames']} frames | {video['duration']} s | "
              f"audio correlation {correlation:.6f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--songti", action="store_true", help="另存为深色试镜的宋体对照片")
    render(parser.parse_args().songti)
