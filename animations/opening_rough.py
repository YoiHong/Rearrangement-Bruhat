"""Silent opening animatic with a selectable scratch narration track (no TTS)."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from manim import (
    DOWN, RIGHT, UP, BOLD, Create, CubicBezier, Dot, FadeIn, FadeOut,
    Indicate, LaggedStart, Line, MathTex, MoveAlongPath, Polygon, Rectangle,
    ReplacementTransform, Scene, Text, Transform, VGroup, tempconfig,
)

from v05_assets import HERE, WIRES
from v05_style import BG, COL, GRID, NW, PAPER, QUIET, ROW, SE


FPS, END = 24, 58
PRICES, PERCENTS = (10, 20, 40), (10, 20, 30)
NEW_PRICES = (10, 30, 40)
SAME, REVERSE, LEFT_PAIR, RIGHT_PAIR = (1, 2, 3), (3, 2, 1), (1, 3, 2), (2, 1, 3)
# Scratch editorial seconds only. The empty interval after the question is intentional.
CUES = (
    (0, 3.5, "十元、二十元、四十元，三件商品。"),
    (3.5, 7.5, "你有三张券，分别能省百分之十、二十和三十。"),
    (7.5, 11, "每件用一张，每张只用一次。你会怎么分？"),
    (13, 18, "把省得最多的券留给最贵的商品，其他两张也顺着配，"),
    (18, 21, "一共省十七元。"),
    (21, 25, "把券倒过来配，只省十一元。"),
    (25, 31, "排序不等式说的就是这件事：顺着配，总和最大；倒过来，总和最小。"),
    (31, 34, "那中间呢？看这两种配法。"),
    (34, 39, "三张券不换，只改一件商品的价格，还会是同一种更省吗？"),
    (39, 43, "我们把价格和折扣先拿走，只留下线。"),
    (43, 47, "从上排左边出发，第一条线去下排第一个位置，"),
    (47, 51, "第二条去第三个，第三条去第二个。"),
    (51, 54, "顺着读，就是“一、三、二”。"),
    (54, END, "这样记下搭档的次序，就得到了一个排列。"),
)
REVERSAL_END = 130
REVERSAL_CUES = (
    (58, 61, "现在把数放回来。"),
    (61, 67, "沿每条线，把两端的数相乘，再把这些乘积加起来，就是这套配法的配对和。"),
    (67, 73, "比如四十元的商品连到百分之二十，光这一条就省八元。"),
    (73, 78, "以后两排都从小到大摆，允许有相等的数。"),
    (78, 81, "配法固定，数可以换。"),
    (81, 89, "我们要找的是：有没有一种配法，不管换上什么有序实数，配对和都不会输给另一种？"),
    (89, 92, "还用刚才那三张券。"),
    (92, 96, "左边按“一、三、二”来配，省十五元；"),
    (96, 100, "右边按“二、一、三”来配，省十六元。"),
    (100, 102.5, "右边多省一元。"),
    (102.5, 108.5, "券和连线都别动。假如中间那件商品从二十元涨到三十元，你猜哪边更省？"),
    (111.5, 114, "只看涨的这十元。"),
    (114, 118, "左边给这件商品用的是百分之三十的券，多省三元；"),
    (118, 122, "右边用的是百分之十的券，只多省一元。"),
    (122, 126, "现在左边省十八元，右边省十七元。"),
    (126, REVERSAL_END, "只改了一张价签，赢家就换了。"),
)


def at(x, y):
    return np.array([x, y, 0.])


def cn(words, size=30, color=PAPER):
    return Text(words, font="Songti SC", weight=BOLD, font_size=size, color=color)


def math(s, size=46, color=PAPER):
    return MathTex(s, font_size=size, color=color)


def stroke(x1, y1, x2, y2, color, width=3):
    return Line(at(x1, y1), at(x2, y2), color=color, stroke_width=width)


def stock():
    # Three silhouettes: a pencil, a spiral notepad, and a clothbound book.
    pencil = VGroup(
        Polygon(at(-.13, -.39), at(.13, -.39), at(.13, .39), at(-.13, .39),
                color=ROW, fill_color=ROW, fill_opacity=.75),
        Polygon(at(-.13, -.39), at(.13, -.39), at(0, -.66),
                color=PAPER, fill_color=PAPER, fill_opacity=1),
        stroke(-.13, .28, .13, .28, PAPER, 2)).rotate(-.64)
    note = VGroup(Rectangle(width=.75, height=.84, color=COL, fill_color=COL, fill_opacity=.13))
    for x in (-.24, -.08, .08, .24):
        note.add(stroke(x, .33, x, .50, PAPER, 3))
    for y in (.14, -.04, -.22):
        note.add(stroke(-.23, y, .17, y, COL, 2))
    book = VGroup(
        Polygon(at(-.47, .3), at(.18, .51), at(.52, .26), at(-.14, .03),
                color=NW, fill_color=NW, fill_opacity=.55),
        Polygon(at(-.47, .3), at(-.14, .03), at(-.14, -.41), at(-.47, -.12),
                color=NW, fill_color=NW, fill_opacity=.22),
        Polygon(at(-.14, .03), at(.52, .26), at(.52, -.20), at(-.14, -.41),
                color=NW, fill_color=NW, fill_opacity=.08))
    for y in (-.26, -.13):
        book.add(stroke(-.06, y, .43, y+.16, NW, 1.6))
    return pencil, note, book


def ticket(percent):
    # Concave bites and a perforated stub make the percentage read as a coupon.
    contour = [(x, y) for x, y in (
        (-1.14, .33), (1.14, .33), (1.14, .11), (1.02, 0), (1.14, -.11),
        (1.14, -.33), (-1.14, -.33), (-1.14, -.11), (-1.02, 0), (-1.14, .11))]
    fill = Polygon(*[at(x, y) for x, y in contour], color=SE, stroke_width=2,
                   fill_color=SE, fill_opacity=.075)
    stub = VGroup(*[stroke(-.80, y, -.80, y+.07, SE, 1.5) for y in (-.23, -.05, .13)])
    word = VGroup(cn("减免", 22, SE), math(rf"{percent}\%", 36)).arrange(RIGHT, buff=.09)
    return VGroup(fill, stub, word.move_to(at(.13, 0)))


def location(i, top):
    return at((i-2)*3.45, .78 if top else -1.12)


def wires(perm):
    result = VGroup()
    for i, j in enumerate(perm, 1):
        p, q = location(i, True), location(j, False)
        bend = RIGHT * (.14 * (i-j)**2)
        result.add(CubicBezier(p, (2*p+q)/3+bend, (p+2*q)/3+bend, q,
                               color=WIRES[i-1], stroke_width=6))
    return result


def rail():
    return VGroup(*[stroke(-3.85, y, 3.85, y, GRID, 2) for y in (.78, -1.12)],
                  *[Dot(location(i, top), radius=.077,
                        color=WIRES[i-1] if top else PAPER).set_z_index(2)
                    for top in (True, False) for i in range(1, 4)])


def amount(perm, prices=PRICES):
    values = [p * PERCENTS[j-1] // 100 for p, j in zip(prices, perm)]
    parts = [math(str(values[0]), 48, WIRES[0])]
    for i in (1, 2):
        parts.extend((math("+", 44, QUIET), math(str(values[i]), 48, WIRES[i])))
    parts += [math("=", 44), math(str(sum(values)), 56, SE), cn("元", 29, SE)]
    return VGroup(*parts).arrange(RIGHT, buff=.13).move_to(at(0, -2.68))


def comparison(perm, x):
    edges = wires(perm)
    nodes = rail()
    values = VGroup()
    for i in range(1, 4):
        values.add(math(str(PRICES[i-1]), 48).next_to(location(i, True), UP, buff=.16),
                   math(rf"{PERCENTS[i-1]}\%", 44, SE).next_to(location(i, False), DOWN, buff=.16))
    return VGroup(nodes, edges, values).scale(.72).move_to(at(x, -.05))


class Opening(Scene):
    end = END

    def construct(self):
        self.camera.background_color = BG
        frame = 0

        def beat(second, duration, *animations):
            nonlocal frame
            start, n = round(second*FPS), round(duration*FPS)
            if start < frame or n < 1:
                raise ValueError("Overlapping shot or empty action")
            if start > frame:
                self.wait((start-frame+1e-6)/FPS, frozen_frame=True)
            self.play(*animations, run_time=(n-1e-6)/FPS)
            frame = start + n

        title = cn("三张券，怎么分？", 44).move_to(at(0, 3.2))
        self.add(title)
        merchandise, coupons = VGroup(), VGroup()
        for i, icon in enumerate(stock(), 1):
            x = location(i, True)[0]
            tag = VGroup(math(str(PRICES[i-1]), 52), cn("元", 26, QUIET)).arrange(RIGHT, buff=.10)
            merchandise.add(VGroup(icon.move_to(at(x, 2.18)), tag.move_to(at(x, 1.30))))
            coupons.add(ticket(PERCENTS[i-1]).move_to(at(x, -1.70)))
        tracks = rail()
        beat(0, 1.8, LaggedStart(*[FadeIn(m, shift=UP*.12) for m in merchandise], lag_ratio=.26))
        beat(3.5, 1.5, FadeIn(tracks), LaggedStart(*[FadeIn(c, shift=UP*.15) for c in coupons],
                                                   lag_ratio=.25))
        rules = cn("一件一券，不重复使用", 28, QUIET).move_to(at(0, -2.66))
        beat(7.5, .55, FadeIn(rules))
        links, total = wires(SAME), amount(SAME)
        beat(13, 2.5, FadeOut(rules), LaggedStart(*[Create(links[i]) for i in (2, 1, 0)],
                                                 lag_ratio=.35))
        beat(16, 1.4, LaggedStart(*[FadeIn(m) for m in total[:5]], lag_ratio=.26))
        beat(18, .65, FadeIn(total[5:]))
        beat(21, 1.55, Transform(links, wires(REVERSE)), FadeOut(total))
        reverse_total = amount(REVERSE)
        beat(23, .85, FadeIn(reverse_total))
        extremes = cn("同序最大，逆序最小", 42).move_to(title)
        beat(25.3, .75, ReplacementTransform(title, extremes))
        left = comparison(LEFT_PAIR, -3.28)
        right = comparison(RIGHT_PAIR, 3.28)
        question = cn("换一批价格，谁更省？", 42).move_to(title)
        beat(31, 1.5, FadeOut(merchandise), FadeOut(coupons), FadeOut(reverse_total),
             ReplacementTransform(extremes, question), ReplacementTransform(links, left[1]),
             ReplacementTransform(tracks, left[0]), FadeIn(left[2]), FadeIn(right))

        # Keep the 132 wires in view while the concrete prices become position labels.
        focus_edges, focus_rail = wires(LEFT_PAIR), rail()
        numbers = VGroup(*[math(str(i), 42, PAPER if top else QUIET)
                           .next_to(location(i, top), UP if top else DOWN, buff=.19)
                           for i in (1, 2, 3) for top in (True, False)])
        read = cn("从左往右，读出搭档", 42).move_to(title)
        beat(39, 1.5, FadeOut(right), ReplacementTransform(question, read),
             ReplacementTransform(left[1], focus_edges), ReplacementTransform(left[0], focus_rail),
             ReplacementTransform(left[2], numbers))
        digits = VGroup(*[math(str(j), 64, WIRES[i]) for i, j in enumerate(LEFT_PAIR)])
        digits.arrange(RIGHT, buff=.35).move_to(at(0, -2.56))
        for i, sec in enumerate((44, 47, 49)):
            point = Dot(location(i+1, True), color=PAPER, radius=.085).set_z_index(3)
            beat(sec, .75, MoveAlongPath(point, focus_edges[i]))
            beat(sec+.75, .4, FadeOut(point), FadeIn(digits[i], shift=DOWN*.12))
        perm_label = cn("一个排列", 42, NW).move_to(title)
        beat(54, .65, ReplacementTransform(read, perm_label))
        if self.end >= REVERSAL_END:
            self.coupon_reversal(beat, perm_label, focus_edges, focus_rail, numbers, digits)
        self.wait((self.end*FPS-frame+1e-6)/FPS, frozen_frame=True)

    def coupon_reversal(self, beat, header, edges, tracks, numbers, digits):
        title = cn("每条线能省多少？", 42).move_to(header)
        values = VGroup()
        for i, (price, rate) in enumerate(zip(PRICES, PERCENTS), 1):
            values.add(math(str(price), 46).next_to(location(i, True), UP, buff=.19),
                       math(rf"{rate}\%", 44, SE).next_to(location(i, False), DOWN, buff=.19))
        beat(58, 1, ReplacementTransform(header, title), ReplacementTransform(numbers, values),
             FadeOut(digits))
        product = math(r"40\times20\%=8", 51).move_to(at(0, -2.56))
        beat(61.5, 1.6, LaggedStart(*[Indicate(e, color=c) for e, c in zip(edges, WIRES)],
                                    lag_ratio=.3))
        beat(67, 1, Indicate(values[4], color=WIRES[2]), Indicate(values[3], color=WIRES[2]),
             Indicate(edges[2], color=PAPER), FadeIn(product))
        formula = math(r"F_{a,b}(w)=\sum_i a_i b_{w(i)}", 46).move_to(product)
        beat(73, 1, ReplacementTransform(product, formula))
        question = cn("换了数字，谁还能保证不输？", 40).move_to(title)
        beat(81, .7, ReplacementTransform(title, question))

        # The two price grids stay put for both rounds; only the middle price changes.
        xs = (-3.28, 3.28)
        perms = (LEFT_PAIR, RIGHT_PAIR)
        left, right = grids = [comparison(perm, x) for perm, x in zip(perms, xs)]
        headings = [math("".join(map(str, perm)), 50).move_to(at(x, 1.58))
                    for perm, x in zip(perms, xs)]
        original = cn("原价时，哪边更省？", 42).move_to(title)
        tag = VGroup(math(rf"{PRICES[1]}\ \to\ {NEW_PRICES[1]}", 35, COL),
                     cn("元", 24, COL)).arrange(RIGHT, buff=.16).move_to(at(0, 2.23))
        beat(89, 1.25, FadeOut(formula), ReplacementTransform(question, original),
             ReplacementTransform(tracks, left[0]), ReplacementTransform(edges, left[1]),
             ReplacementTransform(values, left[2]), FadeIn(right), *[FadeIn(h) for h in headings])
        sums = [amount(perm).scale(.82).move_to(at(x, -1.95)) for perm, x in zip(perms, xs)]
        beat(93, .8, FadeIn(sums[0]))
        beat(97, .8, FadeIn(sums[1]))
        beat(100, .7, Indicate(sums[1][6], color=NW))

        next_title = cn("只改中间那件商品的价格", 42).move_to(title)
        beat(102.5, .7, ReplacementTransform(original, next_title),
             FadeOut(sums[0]), FadeOut(sums[1]))
        marks = []
        for grid in grids:
            old = grid[2][2]
            new = math(str(NEW_PRICES[1]), 48*.72, COL).move_to(old)
            marks.append(ReplacementTransform(old, new))
        beat(105, .7, *marks, FadeIn(tag))
        deltas = [
            math(rf"10\times{PERCENTS[p[1]-1]}\%={PERCENTS[p[1]-1]//10}", 42, COL)
            .move_to(at(x, -1.90)) for p, x in zip(perms, xs)
        ]
        for t, grid, delta in zip((114, 118), grids, deltas):
            beat(t, .85, Indicate(grid[1][1], color=PAPER, scale_factor=1),
                 FadeIn(delta, shift=UP*.10))
        final = [amount(perm, NEW_PRICES).scale(.82).move_to(at(x, -1.95)) for perm, x in zip(perms, xs)]
        beat(122, .8, *[ReplacementTransform(d, s) for d, s in zip(deltas, final)])
        result = cn("同样三张券，赢家换了", 42, NW).move_to(title)
        beat(126, .75, ReplacementTransform(next_title, result), Indicate(final[0][6], color=NW))


def stamp(sec):
    millis = round(sec*1000)
    return f"{millis//3600000:02}:{millis//60000%60:02}:{millis//1000%60:02},{millis%1000:03}"


class CouponOpening(Opening):
    end = REVERSAL_END


def render_rough(scene_type, cues, stem):
    end = scene_type.end
    scratch = HERE/"tmp"
    scratch.mkdir(exist_ok=True)
    os.environ.setdefault("XDG_CACHE_HOME", str(scratch/"cache"))
    os.environ.setdefault("TEXMFVAR", str(scratch/"texmf-var"))
    out = HERE/"output"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch, prefix="opening-") as folder:
        work = Path(folder)
        with tempconfig({"media_dir": str(work), "renderer": "cairo", "pixel_width": 1280,
                         "pixel_height": 720, "frame_rate": FPS, "disable_caching": True,
                         "progress_bar": "none", "verbosity": "WARNING",
                         "notify_outdated_version": False}):
            scene = scene_type()
            scene.render()
            video = scene.renderer.file_writer.movie_file_path
        subs = work/"rough.srt"
        subs.write_text("\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}"
                                    for i, (a, b, text) in enumerate(cues, 1)), encoding="utf-8")
        ready = work/"ready.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-i", str(video), "-i", str(subs),
                        "-map", "0:v:0", "-map", "1:s:0", "-c:v", "copy", "-c:s", "mov_text",
                        "-metadata:s:s:0", "language=zho", "-metadata:s:s:0", "handler_name=粗剪暂定旁白",
                        "-disposition:s:0", "0", "-movflags", "+faststart", str(ready)], check=True)
        streams = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                                      "-of", "json", str(ready)]))["streams"]
        v, sub = streams
        assert (v["codec_name"], v["width"], v["height"], int(v["nb_frames"])) == (
            "h264", 1280, 720, end*FPS)
        assert abs(float(v["duration"])-end) < 1/FPS and sub["codec_name"] == "mov_text"
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(ready), "-map", "0:v",
                        "-f", "null", "-"], check=True)
        dest = out/f"{stem}.mp4"
        version = 1
        while dest.exists():
            version += 1
            dest = out/f"{stem}-v{version:02}.mp4"
        with dest.open("xb") as target, ready.open("rb") as source:
            shutil.copyfileobj(source, target)
        print(f"{dest} | {v['nb_frames']} frames | {v['duration']} s | silent + zh subtitles")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through-reversal", action="store_true", help="继续渲染到第 03 节末尾")
    if parser.parse_args().through_reversal:
        render_rough(CouponOpening, CUES + REVERSAL_CUES, "opening-coupon-reversal")
    else:
        render_rough(Opening, CUES, "opening-rough-silent")
