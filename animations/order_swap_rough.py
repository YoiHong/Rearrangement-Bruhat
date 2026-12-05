"""Chapters 01-05, ending at the non-increasing swap. Offline review only."""

from manim import (
    DOWN, RIGHT, UP, Arrow, Create, CubicBezier, Dot, FadeIn, FadeOut, Group,
    Indicate, LaggedStart, Line, MoveAlongPath, ReplacementTransform, Transform, TransformFromCopy,
    VGroup,
)

from opening_rough import (
    CUES, REVERSAL_CUES, CouponOpening, at, cn, math, render_rough, stroke,
)
from v05_assets import W, WIRES
from v05_style import COL, GRID, NW, PAPER, QUIET, ROW, SE


AFTER = (3, 4, 2, 1)
SWAP_END = 232
ORDER_CUES = (
    (130, 137, "眼前这两种配法，谁也不能保证对所有有序数组都不吃亏。"),
    (137, 140.5, "按这个标准，它们就不可比。"),
    (140.5, 148, "数学里有一种次序叫作偏序，允许有些对象能排出先后，有些彼此不可比。"),
    (148, 154, "我们约定，把配对和总是不小的那个排列放在下方。"),
    (154, 159.5, "这样，沿图往上走，配对和就不会增加。"),
    (159.5, 163, "第一步可以怎么走呢？"),
)
SWAP_CUES = (
    (164, 167, "看“三、一、二、四”。"),
    (167, 174, "上方第二和第四个位置，原来分别连到下方第一和第四个位置。"),
    (174, 176.5, "这两对是顺着配的。"),
    (176.5, 182, "现在只交换它们的搭档，排列就成了“三、四、二、一”。"),
    (182.5, 186, "这次交换会损失多少配对和？"),
    (186, 191, "其余线都没动，作差时就消掉了。"),
    (191, 198, "看剩下这两条：较大的上端原来配较大的下端，现在配了较小的。"),
    (198, 205, "合在一起，损失正好是上面两个数的差，乘以下面两个数的差。"),
    (205, 211, "两排各自从小到大，这两个差都不小于零。"),
    (211, 215.5, "数值具体是多少，我们一次也没用到。"),
    (215.5, 224, "所以，任取原本顺着配的两个位置，交换搭档，配对和就不会增加。"),
    (224, SWAP_END, "两端有相等的数时，也可能一点都不损失。"),
)


def strand(i, j, x):
    p, q = at(x+(i-2.5)*1.25, 1.12), at(x+(j-2.5)*1.25, -.32)
    bend = RIGHT*(.065*(i-j)**2)
    return CubicBezier(p, (2*p+q)/3+bend, (p+2*q)/3+bend, q,
                       color=WIRES[i-1], stroke_width=5.5)


def four_rails(perm, x):
    rails = VGroup(*[stroke(x-2.18, y, x+2.18, y, GRID, 2) for y in (1.12, -.32)])
    lines = VGroup(*[strand(i, j, x) for i, j in enumerate(perm, 1)])
    ticks = VGroup()
    for i in range(1, 5):
        for y, direction, color in ((1.12, UP, WIRES[i-1]), (-.32, DOWN, PAPER)):
            dot = Dot(at(x+(i-2.5)*1.25, y), radius=.067, color=color).set_z_index(2)
            ticks.add(dot, math(str(i), 35).next_to(dot, direction, buff=.085))
    return VGroup(rails, lines, ticks)


def products(perm, x, indices=range(1, 5)):
    pieces = VGroup()
    for i in indices:
        if len(pieces):
            pieces.add(math("+", 32, QUIET))
        pieces.add(math(rf"a_{i}b_{perm[i-1]}", 38, WIRES[i-1]))
    return pieces.arrange(RIGHT, buff=.10).move_to(at(x, -1.35))


class OrderSwap(CouponOpening):
    end = SWAP_END

    def coupon_reversal(self, beat, *opening_objects):
        super().coupon_reversal(beat, *opening_objects)
        self.partial_order(beat)
        self.swap(beat)

    def partial_order(self, beat):
        prior = Group(*self.mobjects)
        title = cn("哪种配法能一直占优？", 42).move_to(at(0, 3.12))
        cols = (-.72, 2.95)
        labels = VGroup(*[math(s, 50).move_to(at(x, 1.95)) for x, s in zip(cols, ("132", "213"))])
        rows = VGroup()
        for y, tag, (left, sign, right) in ((.79, "中间商品 20 元", ("15", "<", "16")),
                                            (-.45, "中间商品 30 元", ("18", ">", "17"))):
            rows.add(cn(tag, 29, QUIET).move_to(at(-3.94, y)),
                     math(left, 56, SE if sign == ">" else PAPER).move_to(at(cols[0], y)),
                     math(sign, 47, COL).move_to(at(1.12, y)),
                     math(right, 56, SE if sign == "<" else PAPER).move_to(at(cols[1], y)))
        unit = cn("省下的金额（元）", 25, QUIET).move_to(at(-3.94, 1.95))
        beat(130, 1, FadeOut(prior), FadeIn(title), FadeIn(labels), FadeIn(unit), FadeIn(rows))
        answer = cn("不可比", 53, NW).move_to(at(0, -1.98))
        beat(137, .72, FadeIn(answer, shift=UP*.18))
        order_title = cn("偏序", 44).move_to(title)
        rules = cn("自反　·　反对称　·　传递", 25, QUIET).move_to(at(0, -2.72))
        beat(141, .7, ReplacementTransform(title, order_title), FadeIn(rules))

        # Use generic u,v here. An upward arrow between the coupon witnesses would be false.
        definition = cn("图中向上走，配对和不增", 40).move_to(order_title)
        arrow = Arrow(at(-3.3, -1.23), at(-3.3, 1.33), buff=0, color=ROW, stroke_width=4)
        low = math("u", 52).next_to(arrow, DOWN, buff=.15)
        high = math("v", 52).next_to(arrow, UP, buff=.15)
        words = cn("对所有非降实数数组", 31, NW).move_to(at(1.5, 1.03))
        eq = math(r"u\le_F v\quad\Longleftrightarrow\quad F_{a,b}(u)\ge F_{a,b}(v)", 42
                  ).move_to(at(1.48, -.06))
        ab = math(r"a_1\le\cdots\le a_n,\quad b_1\le\cdots\le b_n", 33, QUIET
                  ).move_to(at(1.48, -1.05))
        beat(148, .85, FadeOut(VGroup(labels, unit, rows, answer, rules)),
             ReplacementTransform(order_title, definition), FadeIn(low), FadeIn(words), FadeIn(ab))
        beat(151, 1.0, Create(arrow), FadeIn(high))
        beat(154, .75, FadeIn(eq))
        ask = cn("第一步，怎么走？", 34, SE).move_to(at(0, -2.55))
        beat(159.5, .65, FadeIn(ask))

    def swap(self, beat):
        left, right = -3.35, 3.35
        header = cn("只换两条线", 42).move_to(at(0, 3.16))
        before = four_rails(W, 0)
        left_head = VGroup(cn("交换前", 27, QUIET), math("3124", 45)
                           ).arrange(RIGHT, buff=.22).move_to(at(0, 2.18))
        beat(164, 1, FadeOut(Group(*self.mobjects)), FadeIn(header), FadeIn(left_head),
             FadeIn(before[0]), FadeIn(before[2]),
             LaggedStart(*[Create(e) for e in before[1]], lag_ratio=.18))
        active, unchanged = (1, 3), (0, 2)
        beat(167.5, .82, *[before[1][i].animate.set_stroke(opacity=.28) for i in unchanged],
             *[before[1][i].animate.set_stroke(width=7) for i in active])
        for t, i in ((169, 1), (171.5, 3)):
            trace = Dot(radius=.092, color=PAPER).set_z_index(3)
            beat(t, .82, MoveAlongPath(trace, before[1][i]))
            beat(t+.85, .25, FadeOut(trace))
        beat(174.8, 1.12, before.animate.shift(RIGHT*left), left_head.animate.shift(RIGHT*left))
        after = four_rails(W, right)
        for i in unchanged:
            after[1][i].set_stroke(opacity=.28)
        for i in active:
            after[1][i].set_stroke(width=7)
        right_title = cn("交换后", 27, QUIET).move_to(at(right-.65, 2.18))
        perm = math("3421", 45).next_to(right_title, RIGHT, buff=.22)
        swap_note = math(r"w'=w(2\,4)", 34, QUIET).move_to(at(0, -.99))
        beat(176.5, .92, TransformFromCopy(before, after))
        beat(178, 1.30, *[Transform(after[1][i], strand(i+1, AFTER[i], right).set_stroke(width=7))
                           for i in active])
        beat(179.5, .63, FadeIn(right_title), FadeIn(perm), FadeIn(swap_note))
        sums = [products(p, x) for p, x in ((W, left), (AFTER, right))]
        beat(183, .83, FadeOut(swap_note), *[FadeIn(s, shift=UP*.1) for s in sums])
        # Strike only the terms common to both sums; both signs and term order matter.
        slashes = VGroup(*[Line(s[k].get_corner(DOWN-RIGHT), s[k].get_corner(UP+RIGHT),
                                color=PAPER, stroke_width=2.5) for s in sums for k in (0, 4)])
        beat(186.5, .7, Create(slashes))
        short = [products(p, x, (2, 4)) for p, x in ((W, left), (AFTER, right))]
        beat(189, .85, FadeOut(slashes), *[ReplacementTransform(s, r) for s, r in zip(sums, short)])
        beat(193, .85, Indicate(short[0][-1], color=SE), Indicate(short[1][-1], color=SE))

        key = cn("交换前减交换后", 27, QUIET).move_to(at(0, -.95))
        gap = VGroup(math(r"F_{a,b}(3124)-F_{a,b}(3421)=", 38),
                     math(r"(a_4-a_2)", 41, ROW), math(r"(b_4-b_1)", 41, COL))
        gap.arrange(RIGHT, buff=.09).move_to(at(0, -1.79))
        beat(198, .75, FadeOut(VGroup(*short)), FadeIn(key), FadeIn(gap[0]))
        beat(200.0, .64, FadeIn(gap[1]))
        beat(202.5, .64, FadeIn(gap[2]))
        notes = VGroup(*[math(r"\ge0", 33, c).next_to(f, DOWN, buff=.22)
                         for f, c in zip((gap[1], gap[2]), (ROW, COL))])
        beat(205.5, .8, LaggedStart(*[FadeIn(n) for n in notes], lag_ratio=.52))
        order = math(r"a_2\le a_4,\quad b_1\le b_4", 35, NW).move_to(at(0, -2.81))
        beat(209, .6, FadeIn(order))
        conditions = math(r"i<j,\quad w(i)<w(j),\quad w'=w(i\,j)", 34, QUIET).move_to(key)
        general = VGroup(math(r"F_{a,b}(w)-F_{a,b}(w')=", 38),
                         math(r"(a_j-a_i)", 41, ROW), math(r"(b_{w(j)}-b_{w(i)})", 41, COL),
                         math(r"\ge 0", 42, SE))
        general.arrange(RIGHT, buff=.09).move_to(gap)
        last = cn("交换搭档，配对和不增", 41).move_to(header)
        beat(215.5, .92, ReplacementTransform(header, last), ReplacementTransform(key, conditions),
             FadeOut(notes), FadeOut(order), *[ReplacementTransform(a, b) for a, b in zip(gap, general)],
             FadeIn(general[3]))
        equality = VGroup(math(r"a_i=a_j", 35, ROW), cn("或", 26, QUIET),
                          math(r"b_{w(i)}=b_{w(j)}", 35, COL), cn("时，配对和不变", 27, NW)
                          ).arrange(RIGHT, buff=.17).move_to(at(0, -2.71))
        beat(224.3, .75, FadeIn(equality, shift=UP*.12))
        return before, after, left_head, VGroup(right_title, perm), last, VGroup(
            conditions, general, equality)


if __name__ == "__main__":
    render_rough(OrderSwap, CUES + REVERSAL_CUES + ORDER_CUES + SWAP_CUES, "rough-ch01-05")
