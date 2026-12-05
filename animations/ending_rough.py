"""The converse and the return to the coupons. Times are local to this review reel."""

from manim import (
    DOWN, RIGHT, UP, Create, FadeIn, FadeOut, Group, Indicate, Line,
    ReplacementTransform, Scene, SurroundingRectangle, Transform, VGroup,
)

from length_hasse_rough import hasse_graph
from opening_rough import (
    FPS, LEFT_PAIR, NEW_PRICES, PERCENTS, PRICES, RIGHT_PAIR, at, cn, comparison, math,
)
from order_swap_rough import AFTER
from rank_rough import rank
from v05_assets import W
from v05_style import BG, COL, NW, PAPER, QUIET, ROW, S, SE, X, Y, board, perm_label, region, where


RETURN, END = 119, 178
CUES = (
    (0, 4, "刚才两条分界线都放在第二格。"),
    (4, 10, "现在一条往下挪，另一条往右挪，它们不必对齐。"),
    (10, 16, "列的分界之后才放一，行的分界之后才放一；"),
    (16, 21, "两排数仍然从小到大，配对和仍然只数右下角。"),
    (21, 24, "刚才的算法也还管用。"),
    (24, 30, "上面每行恰好一个点，左边每列也恰好一个点。"),
    (30, 37.5, "从总数里减去这些行数和列数，再补上左上角，就得到了右下角的点数。"),
    (37.5, 44, "把两个排列并排放好，两边用同一对分界线。"),
    (44, 51, "假设第一种配法对所有有序数组都不吃亏，"),
    (51, 55, "当然对眼前的零一数组也不吃亏。"),
    (55, 59, "它右下角的点就不会少。"),
    (59, 66, "可两边的总点数相同，减掉的行数和列数也相同。"),
    (66, 69, "消去这些，留下的是什么？"),
    (71, 75.5, "第一幅图的左上角，点数也不会少。"),
    (75.5, 80, "关键在于，分界线是我们随手挑的。"),
    (80, 87, "想检查哪一个左上角矩形，就把零和一的分界放在哪里。"),
    (87, 93, "于是每一个矩形都满足判据："),
    (93, 98, "从第一个排列，确实能沿图走到第二个。"),
    (98, 103, "这就补上了另一半答案。"),
    (103, 108, "这样也答得出，两个方向要是都成立会怎样："),
    (108, 115, "在强 Bruhat 序的图上，两个不同节点不可能互相走到。"),
    (115, RETURN, "所以它们只能是同一个排列。"),
    (RETURN, 126, "回到开头的两种配法：“一、三、二”和“二、一、三”。"),
    (126, 133, "在这张图上，从哪一个出发都不能向上走到另一个。"),
    (133, 140, "中间那件商品涨了十元，两种配法就换了赢家："),
    (140, 146, "原来图上这两个点真的谁也不占先。"),
    (146, 152, "排序不等式告诉我们，哪种配法最大，哪种最小。"),
    (152, 158, "强 Bruhat 序把中间也画了出来："),
    (158, 166, "两排数无论怎样换，只要各自从小到大，"),
    (166, 171, "哪些配法之间的高下始终不会颠倒，现在都能从图上读出来。"),
)


def windows(p, q):
    _, _, cuts = board()
    cuts[0].shift(RIGHT*(q-2)*S)
    cuts[1].shift(DOWN*(p-2)*S)
    cuts[2].become(math(f"q={q}", 32, COL).move_to(at(X+q*S, Y+.88)))
    cuts[3].become(math(f"p={p}", 32, ROW).move_to(at(X+4*S+.59, Y-p*S)))
    return VGroup(region(1, 1, p, q, NW, .22), region(p+1, q+1, 4-p, 4-q, SE, .19), cuts)


def small(obj, x):
    mid = (where(1, 1)+where(4, 4))/2
    return obj.scale(.68, about_point=mid).shift(at(x, .52)-mid)


def point_grid(w):
    grid, dots, _ = board()
    for col, row in enumerate(w, 1):
        dots[col-1].move_to(where(row, col))
    return VGroup(grid, dots)


def readout(p, q):
    return VGroup(*(math(rf"R_{symbol}({p},{q})={rank(w,p,q)}", 37, NW)
                    .move_to(at(x, -1.53)) for x, symbol, w in
                    ((-3.28, "u", W), (3.28, "v", AFTER))))


def shared_cut(p, q):
    return VGroup(math(f"p={p}",36,ROW),math(f"q={q}",36,COL)
                  ).arrange(DOWN,buff=.18).move_to(at(0,.52))


def savings(w, prices):
    return sum(price*PERCENTS[j-1] for price, j in zip(prices, w))//100


class Ending(Scene):
    def beat(self, t, *actions, length=.8):
        start, stop = round(t*FPS), round((t+length)*FPS)
        if start < self.cursor or start >= stop:
            raise ValueError(f"Invalid editorial beat at {t}")
        if self.cursor < start:
            self.wait((start-self.cursor+1e-6)/FPS, frozen_frame=True)
        self.play(*actions, run_time=(stop-start-1e-6)/FPS)
        self.cursor = stop

    def construct(self):
        self.camera.background_color = BG
        self.cursor = 0
        beat = self.beat
        grid = point_grid(W)
        mask = VGroup(region(1,1,2,2,NW,.22).set_z_index(-1), region(3,3,2,2,SE,.19), board()[2])
        rank_tag = math("R_w(2,2)=1",45,NW).move_to(at(-4.95,1.18))
        f_tag = math("F_{a,b}(w)=1",45,SE).move_to(at(4.03,-.98))
        identity = VGroup(*(math(s,48,c) for s,c in zip(
            ("n","-p","-q","+R_w(p,q)","=F_{a,b}(w)"), (PAPER,ROW,COL,NW,SE)
        ))).arrange(RIGHT,buff=.16).move_to(at(0,-2.78+.58*.74))
        carry = VGroup(perm_label(),rank_tag,f_tag,cn("左上点数",24,NW).next_to(rank_tag,UP,buff=.19),
                       cn("右下点数",24,SE).next_to(f_tag,UP,buff=.19),
                       math("a=b=(0,0,1,1)",31,QUIET).next_to(f_tag,DOWN,buff=.26), identity,
                       math(r"a_i=\mathbf{1}_{i>q},\quad b_j=\mathbf{1}_{j>p}",32,QUIET)
                       .move_to(at(0,-3.47+.58)))
        title = cn("两条分界，可以各自移动", 38).move_to(at(0, 3.45))
        self.add(grid, mask, carry)
        beat(.65, FadeOut(carry), FadeIn(title), Transform(mask,windows(2,2)), length=.95)
        beat(4, Transform(mask, windows(3, 2)))
        beat(6.25, Transform(mask, windows(3, 3)))
        beat(8.15, Transform(mask, windows(2, 3)))
        law = math(r"a_i=\mathbf1_{i>q},\quad b_j=\mathbf1_{j>p}", 37).move_to(at(0,-2.65))
        a = math("a=(0,0,0,1)", 40, COL).move_to(at(4.18,1.02))
        b = math("b=(0,0,1,1)", 40, ROW).move_to(at(4.18,.23))
        se = math("F_{a,b}(3124)=1", 37, SE).move_to(at(4.18,-1.04))
        beat(10, FadeIn(a))
        beat(13, FadeIn(b), FadeIn(law))
        beat(16.7, Indicate(grid[1][3], color=SE), FadeIn(se))

        tally = cn("右下角还有几个点？", 38).move_to(title)
        terms = VGroup(*(math(s, 51, c) for s,c in zip(
            ("4", "-2", "-3", "+2", "=1"), (PAPER, ROW, COL, NW, SE))))
        terms.arrange(RIGHT, buff=.24).move_to(at(0,-2.50))
        beat(21, ReplacementTransform(title, tally), FadeOut(law), FadeOut(VGroup(a,b,se)),
             FadeIn(terms[0]))
        rows = region(1,1,2,4,ROW,.21)
        cols = region(1,1,4,3,COL,.15)
        beat(24, FadeIn(rows), FadeIn(terms[1]))
        beat(27, FadeIn(cols), FadeIn(terms[2]))
        beat(32, FadeOut(cols), FadeOut(rows), FadeIn(terms[3]),
             *[Indicate(grid[1][i-1], color=NW) for i in (2,3)])
        beat(35.1, FadeIn(terms[4]), Indicate(grid[1][3], color=SE))

        xs = (-3.28, 3.28)
        heading = cn("两张点阵，共用一对分界", 39).move_to(title)
        left_mask, right_mask = (small(windows(2,3), x) for x in xs)
        left, right = small(point_grid(W),xs[0]), small(point_grid(AFTER),xs[1])
        names = VGroup(*(math(s, 37).move_to(at(x,2.90)) for x,s in zip(xs,("u=3124","v=3421"))))
        beat(37.5, ReplacementTransform(tally, heading), FadeOut(terms),
             ReplacementTransform(grid,left), ReplacementTransform(mask,left_mask),
             FadeIn(right), FadeIn(right_mask), FadeIn(names), length=1.25)
        shared = shared_cut(2,3)
        beat(40.5, FadeIn(shared))
        bound = cn("假设：任意两排非降实数", 28, QUIET).move_to(at(0, -1.64))
        inequality = math(r"F_{a,b}(u)\ge F_{a,b}(v)", 44).move_to(at(0,-2.43))
        beat(44, FadeIn(bound), FadeIn(inequality))
        choose = math(r"a_i=\mathbf1_{i>q},\quad b_j=\mathbf1_{j>p}", 36).move_to(bound)
        beat(51, ReplacementTransform(bound, choose))
        counts = VGroup(*(math(rf"F_{{a,b}}({s})={4-2-3+rank(w,2,3)}", 37, SE)
                          .move_to(at(x,-1.54)) for x,s,w in zip(xs,("u","v"),(W,AFTER))))
        beat(55, FadeOut(choose), FadeIn(counts))
        expanded = VGroup(*(math(s, 41, c) for s,c in zip(
            ("n-p-q", "+", "R_u(p,q)", r"\ge", "n-p-q", "+", "R_v(p,q)"),
            (QUIET, QUIET, NW, PAPER, QUIET, QUIET, NW))))
        expanded.arrange(RIGHT,buff=.16).move_to(inequality)
        beat(59, ReplacementTransform(inequality, expanded))
        beat(62, *[Indicate(expanded[i], color=ROW) for i in (0,4)])
        bars = VGroup(*(Line(expanded[i].get_left()+DOWN*.14, expanded[i].get_right()+UP*.14,
                             color=COL, stroke_width=3.5) for i in (0,4)))
        beat(66, Create(bars))
        reduced = math(r"R_u(p,q)\ \ge\ R_v(p,q)", 46, NW).move_to(expanded)
        numbers = readout(2,3)
        beat(71, FadeOut(bars), ReplacementTransform(expanded,reduced), ReplacementTransform(counts,numbers),
             length=1.0)
        any_cut = cn("任挑一个左上角矩形", 39).move_to(heading)
        beat(75.5, ReplacementTransform(heading,any_cut))
        for t,(p,q) in ((77,(1,2)), (82,(2,1))):
            beat(t, Transform(left_mask,small(windows(p,q),xs[0])),
                 Transform(right_mask,small(windows(p,q),xs[1])), Transform(numbers,readout(p,q)),
                 Transform(shared,shared_cut(p,q)))
        all_boxes = math(r"R_u(p,q)\ge R_v(p,q)\quad(\forall\,p,q)",42,NW).move_to(at(0,.74))
        cited = cn("引用：经典秩矩阵判据",29,QUIET).move_to(at(0,-.15))
        relation = math(r"u\le_{\rm Br}v",53,SE).move_to(at(0,-1.26))
        beat(87, FadeOut(Group(left,right,left_mask,right_mask,names,numbers,shared)), FadeOut(any_cut),
             ReplacementTransform(reduced,all_boxes))
        beat(90, FadeIn(cited))
        beat(93, FadeIn(relation))
        title = cn("哪些比较对所有数组都成立？", 40).move_to(at(0,2.76))
        theorem = math(r"u\le_{\rm Br}v\quad\Longleftrightarrow\quad F_{a,b}(u)\ge F_{a,b}(v)",
                       49).move_to(at(0,.65))
        domain = cn("右侧对所有非降实数数组 a，b 成立", 29, NW).move_to(at(0,-.18))
        box = SurroundingRectangle(VGroup(theorem,domain),buff=.27,color=NW,stroke_width=1.7)
        beat(98, FadeOut(Group(all_boxes,cited)), ReplacementTransform(relation,theorem),
             FadeIn(domain), Create(box), FadeIn(title))
        both = math(r"u\le_{\rm Br}v,\qquad v\le_{\rm Br}u", 39).move_to(at(0,-1.67))
        same = math("u=v", 44, SE).move_to(at(0,-2.53))
        beat(103, FadeIn(both))
        only_up = cn("非空路径的每一步，长度都严格增加", 27, QUIET).move_to(same)
        beat(108, FadeIn(only_up))
        beat(115, ReplacementTransform(only_up,same))
        self.coupons()
        self.wait((END*FPS-self.cursor+1e-6)/FPS,frozen_frame=True)

    def coupons(self):
        beat = self.beat
        xs = (-3.28, 3.28)
        pairs = (LEFT_PAIR, RIGHT_PAIR)
        names = ("132", "213")
        rails = [comparison(w,x) for w,x in zip(pairs,xs)]
        labels = [math(s,47).move_to(at(x,1.73)) for s,x in zip(names,xs)]
        title = cn("回到这两种配法", 40).move_to(at(0,3.15))
        beat(RETURN, FadeOut(Group(*self.mobjects)), FadeIn(title),
             *[FadeIn(g) for g in (*rails,*labels)], length=1.1)

        nodes, edges, levels = hasse_graph()
        def row(tag, prices, y):
            totals = [savings(w,prices) for w in pairs]
            return VGroup(cn(tag,28,QUIET).move_to(at(3.25,y+.29)),
                          math(str(totals[0]),49,SE).move_to(at(2.15,y-.33)),
                          math("<" if totals[0]<totals[1] else ">",40,SE).move_to(at(3.25,y-.33)),
                          math(str(totals[1]),49,SE).move_to(at(4.35,y-.33)))
        top = cn("省下的金额（元）", 30).move_to(at(3.25,2.0))
        heads = VGroup(*(math(s,35,NW).move_to(at(x,1.38)) for s,x in zip(names,(2.15,4.35))))
        old, new = row("中间商品 20 元",PRICES,.38), row("中间商品 30 元",NEW_PRICES,-1.35)
        for s in names:
            nodes[s][0].set_stroke(color=NW,width=2.8).set_z_index(1)
            nodes[s][1].set_z_index(2)
        beat(126, *[ReplacementTransform(g,nodes[s][1][0]) for g,s in zip(rails,names)],
             *[ReplacementTransform(label,nodes[s][1][1]) for label,s in zip(labels,names)],
             *[FadeIn(nodes[s][0]) for s in names], FadeIn(levels),
             FadeIn(VGroup(*[nodes[s] for s in nodes if s not in names])),
             FadeIn(VGroup(*edges.values())), length=1.15)
        beat(129, FadeIn(top), FadeIn(heads), FadeIn(old))
        beat(133, FadeIn(new,shift=UP*.13))
        result = cn("这两个排列不可比", 39).move_to(title)
        beat(140, ReplacementTransform(title,result), *[Indicate(nodes[s][0],color=SE) for s in names])
        big = cn("同序：配对和最大", 30, NW).move_to(at(3.15,-2.25))
        little = cn("逆序：配对和最小", 30, COL).move_to(at(3.15,2.06))
        beat(146, FadeOut(VGroup(top,heads,old,new)), FadeIn(big), Indicate(nodes["123"],color=NW))
        beat(149, FadeIn(little), Indicate(nodes["321"],color=COL))
        last = cn("排序不等式与强 Bruhat 序", 41).move_to(title)
        beat(152, ReplacementTransform(result,last))
        note = cn("沿边向上，配对和不增", 31, SE).move_to(at(3.15,.53))
        domain = cn("对每一组非降数组都成立", 26, QUIET).move_to(at(3.15,-.19))
        beat(158, FadeIn(domain))
        for i,e in enumerate((("123","132"),("132","231"),("231","321"))):
            beat(162+i*1.55, edges[e].animate.set_stroke(color=SE,width=4))
        beat(166, FadeIn(note))
        credit = VGroup(cn("经典秩矩阵判据", 32, NW), cn("Anders Björner · Francesco Brenti", 27),
                        cn("Combinatorics of Coxeter Groups", 26),
                        cn("第 2 章（2005）", 25, QUIET)).arrange(DOWN,buff=.22).move_to(at(3.05,.1))
        beat(171, FadeOut(VGroup(big,little,note,domain)), FadeIn(credit))
