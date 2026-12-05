"""Chapter 08 and the full Songti treatment of the locked V05 soundtrack."""

from manim import (
    DOWN, LEFT, RIGHT, UP, Circle, Create, Dot, FadeIn, FadeOut, Group, GrowFromEdge,
    Indicate, LaggedStart, MoveAlongPath, ReplacementTransform, Scene, Transform, VGroup,
)

from opening_rough import FPS, at, cn, math
from order_swap_rough import AFTER, four_rails
from v05_assets import W, WIRES
from v05_style import (
    BG, COL, NW, PAPER, QUIET, ROW, SE, X, Y, ColorStudy, board, perm_label, region, where,
)


RANK_SECONDS = 100
# Local times in the silent edit. Chapter 09 instead follows the source timeline.
RANK_CUES = (
    (0, 6.5, "还记得“三、一、二、四”里那条从第二个位置去第一个搭档的线吗？"),
    (6.5, 12.5, "把它收成一个点，放在第二列、第一行。"),
    (12.5, 17.5, "每条线都这么收起来，就得到一幅点阵。"),
    (17.5, 24.5, "每个位置用一次，每个搭档也用一次，所以每列、每行都恰好有一个点。"),
    (24.5, 28.5, "现在从左上角框出一个矩形。"),
    (28.5, 36, "边界往右挪一格，可能多进来一个点，也可能一个都没有。"),
    (36, 43.5, "把各种大小的矩形都数一遍，这些点数就是排列的秩矩阵。"),
    (43.5, 47, "这里要借用一个经典判据："),
    (47, 53.5, "从第一个排列能沿图向上走到第二个，当且仅当，"),
    (53.5, 59, "在每一个同样大小的左上角矩形里，"),
    (59, 65, "第一个的点数都不少于第二个的。"),
    (65, 70.5, "这个判据本身有独立的证明，这里直接引用。"),
    (70.5, 76, "还记得那张从二十元改到三十元的价签吗？"),
    (76, 82, "当时我们换一个数，就试出了两种配法的差别。"),
    (82, 89, "现在手上有个更强的条件：比较对所有有序数组都成立。"),
    (89, 98, "能不能专门挑两排数，让配对和恰好数出一块矩形里的点？"),
)


def rank(w, p, q):
    return sum(j <= p for j in w[:q])


def window(p, q):
    return region(1, 1, p, q, NW, .23)


def ring(point, color):
    return Circle(radius=.23, color=color, stroke_width=2.7).move_to(point).set_z_index(3)


class RankIntro(Scene):
    def construct(self):
        self.camera.background_color = BG
        frame = 0

        def beat(t, length, *actions):
            nonlocal frame
            start, stop = round(t*FPS), round((t+length)*FPS)
            if start < frame or stop <= start:
                raise ValueError(f"Invalid beat at {t}")
            if frame < start:
                self.wait((start-frame+1e-6)/FPS, frozen_frame=True)
            self.play(*actions, run_time=(stop-start-1e-6)/FPS)
            frame = stop

        rails = four_rails(W, -3.45)
        grid, dots, _ = board()
        offset = RIGHT*3.6
        grid.shift(offset)
        dots.shift(offset)
        title = cn("一条线，落在哪一格？", 42).move_to(at(0, 3.2))
        w = math("w=3124", 45).move_to(at(-3.45, 2.12))
        self.add(title, w, rails)
        tracer = Dot(rails[1][1].get_start(), color=PAPER, radius=.085).set_z_index(3)
        beat(1.25, .72, *[rails[1][i].animate.set_stroke(opacity=.20) for i in (0, 2, 3)],
             FadeIn(tracer))
        beat(3.25, 1.1, MoveAlongPath(tracer, rails[1][1]))
        beat(5.1, .85, FadeOut(tracer), FadeIn(grid))
        column = region(1, 2, 4, 1, COL, .15).shift(offset)
        row = region(1, 1, 1, 4, ROW, .15).shift(offset)
        note = cn("第 2 列，第 1 行", 33, NW).move_to(at(0, -2.70))
        beat(6.5, .9, ReplacementTransform(rails[1][1], dots[1], path_arc=-.23))
        beat(8.1, .6, GrowFromEdge(column, UP))
        beat(10.1, .65, GrowFromEdge(row, LEFT), FadeIn(note))
        beat(12.5, .58, FadeOut(column), FadeOut(row), FadeOut(note),
             *[rails[1][i].animate.set_stroke(opacity=1) for i in (0, 2, 3)])
        for i, t in ((0, 13.25), (2, 14.55), (3, 15.85)):
            beat(t, .90, ReplacementTransform(rails[1][i], dots[i], path_arc=-.20))
        graphic = VGroup(grid, dots)
        # Keep one fixed board geometry for all later row/column calculations.
        board_shift = LEFT*1.85
        axis_title = cn("一列一点，一行一点", 40).move_to(title)
        beat(17.5, 1.05, FadeOut(VGroup(rails[0], rails[2], w)),
             graphic.animate.shift(board_shift-offset), ReplacementTransform(title, axis_title))
        column = region(1, 2, 4, 1, COL, .18).shift(board_shift)
        row = region(1, 1, 1, 4, ROW, .18).shift(board_shift)
        axes = VGroup(cn("列记输入位置", 30, COL), cn("行记输出搭档", 30, ROW)
                      ).arrange(DOWN, buff=.27).move_to(at(3.33, 1.06))
        pmat = math(r"P_w=\sum_i E_{w(i),i}", 42).move_to(at(3.33, -.70))
        beat(19, .67, GrowFromEdge(column, UP), FadeIn(axes[0]))
        beat(21.3, .70, FadeOut(column), GrowFromEdge(row, LEFT), FadeIn(axes[1]), FadeIn(pmat))

        heading = cn("从左上角开始数", 41).move_to(title)
        box = window(1, 1).shift(board_shift)
        def readout(p, q):
            return math(rf"R_w({p},{q})={rank(W,p,q)}", 47, NW).move_to(at(3.34, .48))
        number = readout(1, 1)
        thresholds = cn("前 p 行，前 q 列", 30, QUIET).move_to(at(3.34, 1.48))
        beat(24.5, .82, FadeOut(row), FadeOut(Group(*axes, pmat)),
             ReplacementTransform(axis_title, heading), FadeIn(box), FadeIn(thresholds), FadeIn(number))
        for p, q, t in ((1, 2, 29), (1, 3, 33), (2, 3, 36.5)):
            new = readout(p, q)
            beat(t, .9, Transform(box, window(p, q).shift(board_shift)), ReplacementTransform(number, new))
            number = new
        array = r"\\".join("&".join(str(rank(W,p,q)) for q in range(1,5)) for p in range(1,5))
        matrix = math(r"R_w=\begin{pmatrix}"+array+r"\end{pmatrix}", 37).move_to(at(3.34,-.85))
        meaning = math(r"R_w(p,q)=\#\{i\le q:w(i)\le p\}", 36, NW).move_to(at(0,-2.74))
        beat(39, .85, FadeOut(thresholds), number.animate.move_to(at(3.34,1.28)), FadeIn(matrix),
             FadeIn(meaning))

        classic = cn("经典秩矩阵判据", 41).move_to(heading)
        def comparison(perm, x):
            g, ds, _ = board()
            for i, value in enumerate(perm, 1):
                ds[i-1].move_to(where(value, i))
            rect = window(1, 2)
            # Scale every layer about the same fixed point (not its individual center).
            mid = (where(1, 1)+where(4, 4))/2
            for obj in (g, ds, rect):
                obj.scale(.67, about_point=mid).shift(at(x,.35)-mid)
            return VGroup(g, ds), rect
        left, lbox = comparison(W, -3.05)
        right, rbox = comparison(AFTER, 3.05)
        labels = VGroup(math("u=3124", 38).move_to(at(-3.05,2.45)),
                        math("v=3421", 38).move_to(at(3.05,2.45)))
        beat(43.5, 1.05, ReplacementTransform(heading, classic), FadeOut(number), FadeOut(matrix), FadeOut(meaning),
             FadeOut(box), ReplacementTransform(graphic, left), FadeIn(right), FadeIn(labels))
        path = math(r"u\le_{\rm Br} v", 43, SE).move_to(at(0,.37))
        beat(47, .72, FadeIn(path))
        sizes = math("p=1,\\quad q=2", 37, QUIET).move_to(at(0,-1.94))
        beat(53.5, .8, FadeIn(lbox), FadeIn(rbox), FadeIn(sizes))
        counts = VGroup(*[math(rf"R_{var}(1,2)={rank(perm,1,2)}", 35, NW)
                          .move_to(at(x,-1.60)) for var,perm,x in (("u",W,-3.05),("v",AFTER,3.05))])
        beat(56.5, .7, FadeIn(counts))
        theorem = math(r"u\le_{\rm Br}v\quad\Longleftrightarrow\quad "
                       r"R_u(p,q)\ge R_v(p,q)\quad(\forall p,q)", 43).move_to(at(0,-2.64))
        beat(59, .9, FadeOut(sizes), FadeIn(theorem))
        cited = cn("这里引用判据", 29, QUIET).move_to(path)
        beat(65, .65, ReplacementTransform(path, cited))

        coupon = cn("只改中间那件商品的价格", 40).move_to(classic)
        price = VGroup(math("20",56), cn("元",26,QUIET), math(r"\longrightarrow",40,COL),
                       math("30",56,COL), cn("元",26,QUIET)).arrange(RIGHT,buff=.16).move_to(at(0,1.57))
        rows = VGroup(*[VGroup(math(code,40), math(sums,42,NW)).arrange(DOWN,buff=.36)
                        for code,sums in (("132",r"15\ \to\ 18"),("213",r"16\ \to\ 17"))]
                      ).arrange(RIGHT,buff=2.25).move_to(at(0,-.42))
        unit = cn("省下的金额（元）", 25, QUIET).move_to(at(0,-1.86))
        beat(70.5, .88, FadeOut(Group(left,right,labels,lbox,rbox,counts,cited,theorem)),
             ReplacementTransform(classic,coupon), FadeIn(price))
        beat(76, .78, FadeIn(rows), FadeIn(unit))
        general = cn("对所有非降数组都成立", 40).move_to(coupon)
        premise = math(r"F_{a,b}(u)\ge F_{a,b}(v)", 50, NW).move_to(at(0,.40))
        beat(82,.80, ReplacementTransform(coupon,general), FadeOut(Group(price,rows,unit)), FadeIn(premise))
        g, ds, _ = board()
        perm = perm_label()
        ask = VGroup(cn("怎样选两排数，", 33), cn("才能让配对和等于点数？", 29, SE)
                     ).arrange(DOWN,buff=.24).move_to(at(4,.42))
        beat(89,.95, FadeOut(general), FadeOut(premise), FadeIn(perm), FadeIn(g), FadeIn(ds))
        beat(91,.75, FadeIn(ask))
        beat(99,.55, FadeOut(ask))
        self.wait((RANK_SECONDS*FPS-frame+1e-6)/FPS, frozen_frame=True)


class FullV05(ColorStudy):
    full_track = True
    label_font, label_weight = "Songti SC", "BOLD"
    caption_lift = .58

    def introduce(self, go, time, perm, dots, cuts):
        start = {s["id"]:s["speech_start"] for s in time["segments"]}
        title = cn("选两排有序数", 35).move_to(at(4.23,1.73))
        a = math(r"a_1\le\cdots\le a_4", 35, COL).move_to(at(4.23,.77))
        b = math(r"b_1\le\cdots\le b_4", 35, ROW).move_to(at(4.23,-.03))
        go(0, FadeIn(title), FadeIn(a), FadeIn(b))
        col = math("a_i", 33, COL).move_to(at(X-.50,Y+.78))
        row = math("b_j", 33, ROW).move_to(at(X-1.03,Y+.27))
        weights = [VGroup(*[math(str(int(i>2)), 38, color).move_to(
            at(where(1,i)[0],Y+.78) if top else at(X-1.03,where(i,1)[1]))
            for i in range(1,5)]) for top,color in ((True,COL),(False,ROW))]
        go(3.07, FadeIn(col), FadeIn(row))
        go(5.56, FadeOut(a), FadeOut(b), *[FadeIn(w[:2]) for w in weights])
        go(7.11, *[FadeIn(w[2:]) for w in weights])
        product = math(r"a_i\, b_{w(i)}", 47).move_to(at(4.23,.55))
        title2 = cn("哪一个点贡献一？", 33).move_to(title)
        go(start["both_one"], ReplacementTransform(title,title2), FadeIn(product))
        cols, rows = region(1,3,4,2,COL,.17), region(3,1,2,4,ROW,.17)
        se = region(3,3,2,2,SE,.24)
        go(10.33, GrowFromEdge(cols,UP), length=.72)
        go(13.00, GrowFromEdge(rows,LEFT), length=.72)
        win, miss = ring(dots[3],SE), ring(dots[2],WIRES[2])
        one = math(r"a_4 b_4=1\times1=1", 39, SE).move_to(product)
        zero = math(r"a_3 b_2=1\times0=0", 39).move_to(at(4.23,-.40))
        go(14.37, FadeOut(cols), FadeOut(rows), FadeIn(se), Create(win), ReplacementTransform(product,one))
        go(16.41, Create(miss), FadeIn(zero))
        result = cn("配对和就是右下点数", 33, SE).move_to(title)
        go(start["count_southeast"], ReplacementTransform(title2,result), FadeOut(win), FadeOut(miss),
           FadeOut(one), FadeOut(zero))
        count = math(r"F_{a,b}(w)=\#\{i>q:w(i)>p\}", 33).move_to(at(4.23,.48))
        go(21.42, FadeIn(count))
        concrete = cn("分界放在第二格后", 34).move_to(title)
        go(start["example"], FadeOut(count), FadeOut(se), FadeOut(Group(col,row,*weights)),
           ReplacementTransform(result,concrete))
        for i,t in enumerate((25.92,26.99,27.89,28.57)):
            go(t, Indicate(perm[i+1],color=PAPER), Indicate(dots[i],color=PAPER,scale_factor=1.45),
               length=.40)
        go(29.84, Create(cuts[0]), FadeIn(cuts[2]), length=.68)
        go(31.24, Create(cuts[1]), FadeIn(cuts[3]), length=.68)
        go(33.52, FadeIn(se), Create(win))
        answer = math(r"F_{a,b}(3124)=1", 43, SE).move_to(at(4.23,.40))
        go(35.81, FadeIn(answer))
        go(start["inclusion_exclusion"]-.70, FadeOut(concrete), FadeOut(answer), FadeOut(se),
           FadeOut(win), length=.65)
