"""The V05 Cairo scene. Render with render_v05.py to include the approved audio."""

import math

import numpy as np
from manim import (
    BOLD, LEFT, RIGHT, UP, WHITE, Circle, Create, DashedLine,
    Dot, FadeIn, FadeOut, GrowFromEdge, LaggedStart, Line, MathTex, Rectangle,
    ReplacementTransform, Scene, Text, VGroup, config,
)

from v05_assets import FPS, W, WIRES, timeline


INK, MUTED, RAIL = "#20272B", "#59636B", "#CED4D7"
MINT, GOLD = "#E1F2EE", "#FFF0C5"
TEAL, OCHRE = WIRES[0], "#856000"
GX, GY, CELL = -5.15, 1.18, 1.0  # upper-left corner; row numbers increase downward
RX = 0.63


def xy(x, y):
    return np.array([x, y, 0.0])


def cell(row, col):
    return xy(GX + (col - 0.5) * CELL, GY - (row - 0.5) * CELL)


def zone(row, col, rows, cols, color, opacity=1, layer=-3):
    return (Rectangle(width=CELL * cols, height=CELL * rows, stroke_width=0,
                      fill_color=color, fill_opacity=opacity)
            .move_to(cell(row + (rows - 1) / 2, col + (cols - 1) / 2))
            .set_z_index(layer))


def text(words, size, color=INK, bold=False, serif=False):
    return Text(words, font="Songti SC" if serif else "Hiragino Sans GB",
                weight=BOLD if bold else "NORMAL", color=color, font_size=size)


def formula(tex, size=42, color=INK):
    return MathTex(tex, font_size=size, color=color)


def left(obj, x, y, width=None):
    if width and obj.width > width:
        obj.scale_to_fit_width(width)
    return obj.move_to(xy(x + obj.width / 2, y))


def ring(dot, color, radius=0.22):
    return Circle(radius=radius, color=color, stroke_width=2.6).move_to(dot).set_z_index(4)


class V05(Scene):
    def hold_to(self, seconds):
        frame = round(seconds * FPS)
        count = frame - self.cursor
        if count < 0:
            raise ValueError(f"overlapping animation at {seconds:.3f}s")
        if count:
            # Cairo truncates frozen waits, but samples moving clips with arange.
            self.wait((count + 1e-6) / FPS, frozen_frame=True)
        self.cursor = frame

    def beat(self, start, *actions, length=0.50):
        self.hold_to(start)
        count = max(1, round((start + length) * FPS) - self.cursor)
        self.play(*actions, run_time=(count - 1e-6) / FPS)
        self.cursor += count

    def heading(self, number, label, title):
        return VGroup(
            left(text(f"{number:02d}   /   {label}", 23, TEAL), RX, 1.83),
            left(text(title, 34, bold=True, serif=True), RX, 1.10, 6.0),
        )

    def construct(self):
        if config.frame_rate != FPS:
            raise ValueError(f"Use the review preset ({FPS} fps).")
        data = timeline()
        start = {s["id"]: s["speech_start"] for s in data["segments"]}
        self.cursor = 0
        self.camera.background_color = WHITE

        top = left(text("排序不等式与强 Bruhat 序", 21, MUTED), -6.47, 3.56)
        title = left(text("用零和一，把点积变成数点", 44, bold=True, serif=True),
                     -6.47, 2.94)
        folio = text("V05   /   矩形计数", 22, MUTED).move_to(xy(5.40, 3.52))
        rule = Line(xy(-6.47, 2.49), xy(6.47, 2.49), color=RAIL, stroke_width=1.2)
        self.add(top, title, folio, rule)

        grid = VGroup()
        for k in range(5):
            grid.add(Line(xy(GX + k, GY), xy(GX + k, GY - 4), color=RAIL,
                          stroke_width=1.5),
                     Line(xy(GX, GY - k), xy(GX + 4, GY - k), color=RAIL,
                          stroke_width=1.5))
        indices = VGroup()
        a_axis, b_axis = [], []
        for i in range(1, 5):
            x, y, _ = cell(i, i)
            indices.add(formula(str(i), 30, MUTED).move_to(xy(x, GY + 0.27)),
                        formula(str(i), 30, MUTED).move_to(xy(GX - 0.30, y)))
            a_axis.append(formula(str(int(i > 2)), 36, INK).move_to(xy(x, GY + 0.82)))
            b_axis.append(formula(str(int(i > 2)), 36, INK).move_to(xy(GX - 0.90, y)))
        axis_names = VGroup(formula("a_i", 30, MUTED).move_to(xy(GX - 0.48, GY + 0.82)),
                            formula("b_j", 30, MUTED).move_to(xy(GX - 0.90, GY + 0.28)))
        dots = [Dot(cell(row, i), radius=0.115, color=color).set_z_index(2)
                for i, (row, color) in enumerate(zip(W, WIRES), 1)]
        perm = formula(r"w=3124", 38).move_to(xy(GX + 2, -3.32))
        self.add(grid, indices, *dots, perm)

        # 01. Leave column/row indices visible when adding the separate weights.
        h1 = self.heading(1, "阶跃权重", "先选两组有序数组")
        a = left(formula(r"a_1\le a_2\le a_3\le a_4"), RX, 0.08)
        b = left(formula(r"b_1\le b_2\le b_3\le b_4"), RX, -0.87)
        note = left(text("第一组对应列，第二组对应行。", 24, MUTED), RX, -1.94)
        self.add(h1, a, b, note)
        aa = left(formula(r"a=(0,0,1,1)"), RX, 0.08)
        bb = left(formula(r"b=(0,0,1,1)"), RX, -0.87)
        self.beat(start["choose_weights"] + 3.07, FadeIn(axis_names))
        self.beat(5.56, ReplacementTransform(a, aa), ReplacementTransform(b, bb),
                  *[FadeIn(o) for o in a_axis[:2] + b_axis[:2]], length=0.65)
        self.beat(7.11, *[FadeIn(o) for o in a_axis[2:] + b_axis[2:]])

        # 02. The two strips intersect in the south-east; a zero example sits outside.
        h2 = self.heading(2, "逐点相乘", "哪一个点贡献一？")
        prod = left(formula(r"a_i\,b_{w(i)}", 48), RX, 0.08)
        self.beat(start["both_one"], FadeOut(h1), FadeOut(aa), FadeOut(bb), FadeOut(note),
                  FadeIn(h2), FadeIn(prod))
        cols = zone(1, 3, 4, 2, GOLD)
        rows = zone(3, 1, 2, 4, GOLD)
        se = zone(3, 3, 2, 2, GOLD, layer=-2)
        self.beat(10.33, GrowFromEdge(cols, UP), length=0.72)
        self.beat(13.00, GrowFromEdge(rows, LEFT), length=0.72)
        win = ring(dots[3], OCHRE)
        one = left(formula(r"a_4 b_4=1\times1=1", 43, OCHRE), RX, 0.08)
        self.beat(14.37, FadeIn(se), FadeOut(rows), FadeOut(cols), Create(win),
                  ReplacementTransform(prod, one))
        zero = left(formula(r"a_3 b_2=1\times0=0", 39), RX, -0.94)
        miss = ring(dots[2], WIRES[2])
        self.beat(16.41, Create(miss), FadeIn(zero))

        # 03. Give the viewer a clean interval in which to count before showing 1.
        h3 = self.heading(3, "右下矩形", "配对和就是点数")
        count = left(formula(r"F_{a,b}(w)=\#\{i>q:w(i)>p\}", 39), RX, -0.03, 5.98)
        count_note = left(text("只数黄色区域里的点。", 26, OCHRE), RX, -1.10)
        self.beat(start["count_southeast"], FadeOut(h2), FadeOut(one), FadeOut(zero),
                  FadeOut(miss), FadeOut(win), FadeIn(h3))
        self.beat(21.42, FadeIn(count), FadeIn(count_note))

        # 04. Follow the spoken permutation, then place both separators.
        h4 = self.heading(4, "四阶例子", "把分界放在第二格后")
        digits = [formula(str(row), 47, color) for row, color in zip(W, WIRES)]
        word = VGroup(formula("w=", 44), *digits).arrange(RIGHT, buff=0.13)
        left(word, RX, 0.01)
        self.beat(start["example"], FadeOut(h3), FadeOut(count), FadeOut(count_note),
                  FadeOut(axis_names), *[FadeOut(o) for o in a_axis + b_axis],
                  FadeIn(h4), FadeIn(word))
        cursor = ring(dots[0], WIRES[0])
        self.beat(25.92, Create(cursor), length=0.32)
        for index, t in enumerate((26.99, 27.89, 28.57), 1):
            other = ring(dots[index], WIRES[index])
            self.beat(t, FadeOut(cursor), FadeIn(other), length=0.28)
            cursor = other
        split_q = DashedLine(xy(GX + 2, GY + 0.07), xy(GX + 2, GY - 4.08),
                             color=INK, stroke_width=2.6, dash_length=0.095)
        split_p = DashedLine(xy(GX - 0.09, GY - 2), xy(GX + 4.09, GY - 2),
                             color=INK, stroke_width=2.6, dash_length=0.095)
        q = formula("q=2", 32).move_to(xy(GX + 2, GY + 0.78))
        p = left(formula("p=2", 32), GX + 4.17, GY - 2)
        self.beat(29.84, FadeOut(cursor), Create(split_q), FadeIn(q), length=0.68)
        self.beat(31.24, Create(split_p), FadeIn(p), length=0.68)
        spot = ring(dots[3], OCHRE)
        self.beat(33.52, Create(spot))
        answer = left(formula(r"F_{a,b}(3124)=1", 46, OCHRE), RX, -1.19)
        self.beat(35.81, FadeIn(answer))

        # 05. Two different strokes make the duplicate subtraction visible.
        h5 = self.heading(5, "容斥计数", "从全部四个点开始")
        entries = []
        for j, (name, value) in enumerate((
            ("全部的点", "4"), ("减去上方两行", "-2"),
            ("减去左边两列", "-2"), ("补回左上交集", "+1"),
        )):
            y = 0.22 - 0.71 * j
            color = TEAL if j == 3 else INK
            entries.append(VGroup(left(text(name, 27, color), RX, y),
                                  formula(value, 42, color).move_to(xy(5.24, y))))
        self.beat(start["inclusion_exclusion"], FadeOut(h4), FadeOut(word), FadeOut(answer),
                  FadeOut(spot), FadeOut(se), FadeIn(h5), FadeIn(entries[0]))
        top_mask = zone(1, 1, 2, 4, "#DCE1E3", 0.61)
        left_mask = zone(1, 1, 4, 2, "#CED4D7", 0.59, layer=-2)

        def strike(i, dx):
            c = dots[i].get_center()
            delta = xy(dx, 0.185)
            return Line(c - delta, c + delta, color=INK, stroke_width=3.2).set_z_index(5)

        top_ids = [i for i, row in enumerate(W) if row <= 2]
        left_ids = [0, 1]
        top_marks = [strike(i, 0.185) for i in top_ids]
        left_marks = [strike(i, -0.185) for i in left_ids]
        row_start = data["cues"][5]["start"]
        self.beat(row_start, GrowFromEdge(top_mask, UP), FadeIn(entries[1]), length=0.75)
        self.beat(41.64, *[Create(m) for m in top_marks])
        self.beat(43.73, GrowFromEdge(left_mask, LEFT), FadeIn(entries[2]), length=0.78)
        self.beat(45.57, *[Create(m) for m in left_marks])
        nw = zone(1, 1, 2, 2, MINT, layer=-1)
        cross = ring(dots[1], TEAL, 0.29)
        double = left(text("左上这个点扣了两次。", 24, MUTED), RX, -2.72)
        self.beat(47.65, FadeIn(nw), Create(cross), FadeIn(double))
        single = left(text("补回一次，它仍被扣掉一次。", 24, TEAL), RX, -2.72)
        self.beat(50.64, FadeOut(left_marks[1]), FadeIn(entries[3]),
                  FadeOut(double), FadeIn(single), length=0.55)

        # 06. Match the two colours to the two corners and the final identity.
        h6 = self.heading(6, "计数恒等式", "用左上点数，求右下点数")
        f = left(formula(r"F_{a,b}(w)=1", 37, OCHRE), RX, 0.38)
        r = left(formula(r"R_w(2,2)=1", 37, TEAL), RX + 3.05, 0.38)
        parts = [formula(s, 49) for s in ("1=", "4", "-2", "-2", "+1")]
        left(VGroup(*parts).arrange(RIGHT, buff=0.12), RX, -0.56)
        general = left(formula(r"F_{a,b}(w)=n-p-q+R_w(p,q)", 42), RX, -1.88, 5.99)
        general_note = left(formula(r"a_i=\mathbf{1}_{i>q},\quad b_j=\mathbf{1}_{j>p}",
                                    30, MUTED), RX, -2.63)
        rank_note = left(formula(r"R_w(p,q)=\#\{i\le q:w(i)\le p\}", 30, TEAL),
                         RX, -3.24)
        self.beat(start["identity"], FadeOut(h5), *[FadeOut(o) for o in entries],
                  FadeOut(single), FadeOut(cross), *[FadeOut(o) for o in top_marks],
                  FadeOut(left_marks[0]), FadeOut(top_mask), FadeOut(left_mask),
                  FadeIn(se), FadeIn(h6), FadeIn(f), FadeIn(r))
        self.beat(53.91, FadeIn(parts[0]), length=0.36)
        self.beat(55.47, LaggedStart(*[FadeIn(o) for o in parts[1:4]],
                                     lag_ratio=0.7), length=1.35)
        self.beat(57.37, FadeIn(parts[4]), length=0.36)
        self.beat(58.00, FadeIn(general), FadeIn(general_note), FadeIn(rank_note), length=0.42)
        self.hold_to(math.ceil(data["duration_seconds"] * FPS) / FPS)
