"""Chapters 01-07: count crossing pairs, then walk a strong Bruhat cover graph."""

from itertools import combinations

from manim import (
    DOWN, RIGHT, UP, Arrow, Create, CubicBezier, Dot, Ellipse, FadeIn, FadeOut, Group,
    Indicate, LaggedStart, MathTex, MoveAlongPath, ReplacementTransform, SurroundingRectangle, VGroup,
)

from opening_rough import CUES, REVERSAL_CUES, at, cn, math, render_rough, stroke
from order_swap_rough import AFTER, ORDER_CUES, SWAP_CUES, OrderSwap
from v05_assets import W, WIRES
from v05_style import BG, COL, GRID, NW, PAPER, QUIET, ROW, SE


LENGTH_CUES = (
    (232, 235, "再看刚才的两幅图。"),
    (235, 241, "两条线从上往下，如果交换了左右次序，它们就交叉了。"),
    (241, 244.5, "这样的一对叫逆序对。"),
    (244.5, 249, "数一共有几对，就得到这个排列的长度。"),
    (249, 255.5, "“三、一、二、四”里，三越过了一和二，一共两对。"),
    (255.5, 262.5, "换完搭档，变成“三、四、二、一”，数出来有五对。"),
    (262.5, 266.5, "你甚至能找到一对旧交叉消失了："),
    (266.5, 273.5, "第一和第二条线刚才交叉，现在不交叉了。"),
    (273.5, 276.5, "增加的是总数。"),
    (276.5, 283.5, "一般地，把顺着配的一对换成逆着配，长度就严格增加。"),
    (283.5, 287.5, "于是可以按长度摆放这些排列。"),
    (287.5, 293, "这一次，我们从第二层跳到了第五层。"),
)
HASSE_END = 384
HASSE_CUES = (
    (293, 298.5, "从一个排列出发，只做这种让长度增加的交换。"),
    (298.5, 305, "能走到哪些排列，我们就把哪些排列放在它的上方。"),
    (305, 308.5, "这就是强 Bruhat 序。"),
    (308.5, 315.5, "路可以接起来，而且每一步长度都在增加，走出去就绕不回原地。"),
    (315.5, 323, "画图时，能经由中间节点走到的地方，不必再连一条直达的边。"),
    (323, 329, "只保留不能再拆的那些步，就得到眼前这张 Hasse 图。"),
    (329, 335.5, "比如刚才从二层跳到五层，交换一次就够；"),
    (335.5, 343.5, "图上却要走三条边，中间两个排列也能看得一清二楚。"),
    (343.5, 348, "从这里往上一层，只有这三条边。"),
    (348, 353, "右边这个点也高一层，却没有一条边通向它。"),
    (353, 358.5, "再看刚才那条金色的路：每走一步，配对和都不会增加。"),
    (358.5, 361.5, "我们有了半个答案。"),
    (361.5, 367, "可这张图会不会漏掉什么？"),
    (367, 373, "有没有两种配法，无论换什么数，"),
    (373, 378.5, "第一种的配对和都不小于第二种的，"),
    (378.5, HASSE_END, "偏偏找不到一条向上的路从第一种走到第二种？"),
)

CHAIN = (W, (3, 2, 1, 4), (3, 2, 4, 1), AFTER)
S3_ROWS = (("123",), ("132", "213"), ("231", "312"), ("321",))
S3_EDGES = (
    ("123", "132"), ("123", "213"), ("132", "231"), ("132", "312"),
    ("213", "231"), ("213", "312"), ("231", "321"), ("312", "321"),
)
# Left-to-right order of the existing V07 layout; vertical coordinates are lengths.
S4_ROWS = (("1234",), ("2134", "1324", "1243"),
           ("3124", "2314", "2143", "1423", "1342"),
           ("4123", "3214", "3142", "2413", "2341", "1432"),
           ("4213", "4132", "3412", "3241", "2431"),
           ("4312", "4231", "3421"), ("4321",))


def inversions(w):
    return tuple((i, j) for i, j in combinations(range(1, len(w)+1), 2)
                 if w[i-1] > w[j-1])


def pair_label(pair):
    i, j = pair
    label = MathTex("(", str(i), ",", str(j), ")", font_size=39, color=PAPER)
    for digit, k in ((label[1], i), (label[3], j)):
        digit.set_color(WIRES[k-1]).set_stroke(width=.65)
    return label


def illuminate(diagram, pair=()):
    return [line.animate.set_stroke(width=7 if i in pair else 5.5,
                                    opacity=1 if not pair or i in pair else .16)
            for i, line in enumerate(diagram[1], 1)]


def miniature(perm, step, height):
    n = len(perm)

    def point(i, top):
        return at((i-(n+1)/2)*step, (1 if top else -1)*height/2)

    out = VGroup(stroke(-n*step/2, height/2, n*step/2, height/2, GRID, 1.8),
                 stroke(-n*step/2, -height/2, n*step/2, -height/2, GRID, 1.8))
    for i, j in enumerate(perm, 1):
        a, b = point(i, True), point(j, False)
        bend = RIGHT*(.03*step*(i-j)**2)
        out.add(CubicBezier(a, (2*a+b)/3+bend, (a+2*b)/3+bend, b,
                            color=WIRES[i-1], stroke_width=3.2))
    for i in range(1, n+1):
        out.add(Dot(point(i, True), radius=.045, color=WIRES[i-1]),
                Dot(point(i, False), radius=.04, color=PAPER))
    return out


def hasse_graph():
    nodes, levels = {}, VGroup()
    for rank, row in enumerate(S3_ROWS):
        y = -2.28+1.46*rank
        levels.add(math(str(rank), 32, QUIET).move_to(at(-6.1, y)),
                   stroke(-5.86, y, -5.67, y, QUIET, 2))
        for code, x in zip(row, (-2.76,) if len(row) == 1 else (-4.36, -1.16)):
            pic = miniature(tuple(map(int, code)), .30, .42)
            label = VGroup(pic, math(code, 37)).arrange(RIGHT, buff=.16).move_to(at(x, y))
            border = SurroundingRectangle(label, buff=.115, color=GRID, stroke_width=1.4,
                                          fill_color=BG, fill_opacity=1)
            nodes[code] = VGroup(border, label)
    levels.add(stroke(-5.76, -2.36, -5.76, 2.23, GRID, 1.8),
               math(r"\ell", 35, QUIET).move_to(at(-6.10, 2.58)))
    edges = {(a, b): stroke(*nodes[a].get_top()[:2], *nodes[b].get_bottom()[:2], QUIET, 2.5)
             for a, b in S3_EDGES}
    return nodes, edges, levels


def s4_covers():
    levels = {w: k for k, row in enumerate(S4_ROWS) for w in row}
    for w, level in levels.items():
        for i, j in combinations(range(4), 2):
            v = list(w)
            v[i], v[j] = v[j], v[i]
            v = "".join(v)
            if levels[v] == level + 1:
                yield w, v


def word_node(word, size, color, position):
    label = math(word, size, color).move_to(position)
    border = SurroundingRectangle(label, buff=.075, color=color, stroke_width=1.3,
                                  fill_color=BG, fill_opacity=1)
    border.set_z_index(2)
    label.set_z_index(3)
    return VGroup(border, label)


def s4_passage(beat, title, single, stops, steps):
    chain = tuple("".join(map(str, w)) for w in CHAIN)
    path = tuple(zip(chain, chain[1:]))
    nodes, levels = {}, VGroup()
    for k, row in enumerate(S4_ROWS):
        y = -2.13 + .74*k
        levels.add(math(str(k), 26, QUIET).move_to(at(-5.88, y)))
        for j, w in enumerate(row):
            pos = at((j-(len(row)-1)/2)*1.90, y)
            nodes[w] = word_node(w, 32, SE if w in chain else QUIET, pos)
    levels.add(math(r"\ell", 28, QUIET).move_to(at(-5.88, 2.77)))
    edges = {e: stroke(*nodes[e[0]].get_center()[:2], *nodes[e[1]].get_center()[:2],
                       SE if e in path else GRID, 4.1 if e in path else 1.5)
             .set_z_index(-1 if e in path else -2) for e in s4_covers()}
    others = VGroup(*(n for w, n in nodes.items() if w not in chain))
    rest = VGroup(*(line for e, line in edges.items() if e not in path))
    overview = VGroup(math("S_4", 46, ROW), cn("的 Hasse 图", 39)).arrange(RIGHT, buff=.18).move_to(title)
    # Carry the four existing numbers and their actual three edges into the full graph.
    beat(341, 1.02, ReplacementTransform(title, overview), FadeOut(single),
         *[FadeOut(VGroup(stop[0], stop[2])) for stop in stops],
         *[ReplacementTransform(stop[1], nodes[w][1]) for stop, w in zip(stops, chain)],
         *[FadeIn(nodes[w][0]) for w in chain],
         *[ReplacementTransform(step, edges[e]) for step, e in zip(steps, path)])
    beat(342.08, .77, FadeIn(rest), FadeIn(others), FadeIn(levels))

    root, other = chain[0], "1432"
    targets = S4_ROWS[3]
    selected = (root,) + targets
    # A ReplacementTransform mutates its source geometry even after removing it.
    restored = {w: nodes[w].copy() for w in selected}
    focus = {w: word_node(w, 46, PAPER, at((j-2.5)*1.84, 1.13))
             for j, w in enumerate(targets)}
    focus[root] = word_node(root, 48, SE, at(-2.76, -1.16))
    next_level = cn("从 3124 出发，上一层能到哪里？", 39).move_to(title)
    labels = VGroup(cn("第三层", 24, QUIET).move_to(at(-6.08, 1.13)),
                    cn("第二层", 24, QUIET).move_to(at(-6.08, -1.16)))
    kept = VGroup(*(nodes[w] for row in S4_ROWS for w in row if w not in selected))
    lines = VGroup(*edges.values())
    beat(343.5, 1.04, ReplacementTransform(overview, next_level), FadeOut(kept),
         FadeOut(lines), FadeOut(levels), FadeIn(labels),
         *[ReplacementTransform(nodes[w], focus[w]) for w in selected])
    exits = VGroup()
    for j, w in enumerate(v for v in targets if (root, v) in edges):
        line = stroke(*focus[root].get_top()[:2], *focus[w].get_bottom()[:2], NW, 4)
        exits.add(line)
        beat(344.72 + .78*j, .55, Create(line), focus[w][0].animate.set_stroke(color=NW),
             focus[w][1].animate.set_color(NW))
    halo = Ellipse(width=1.63, height=.90, stroke_width=3, color=COL).move_to(focus[other])
    no_route = math(r"3124\not\le_{\rm Br}1432", 41, COL).move_to(at(0, -2.56))
    beat(348, .62, Create(halo), focus[other][1].animate.set_color(COL))
    beat(350, .62, FadeIn(no_route))

    gold_title = cn("沿金色路径，配对和不增", 40).move_to(title)
    beat(353, .96, FadeOut(VGroup(labels, exits, halo, no_route)), FadeIn(levels),
         FadeIn(kept), FadeIn(lines), ReplacementTransform(next_level, gold_title),
         *[ReplacementTransform(focus[w], restored[w]) for w in selected])
    terms = VGroup(*(math(prefix + rf"F_{{a,b}}({w})", 34, SE if i else PAPER)
                     for i, (prefix, w) in enumerate(zip(("", r"\ge ", r"\ge ", r"\ge "), chain))))
    terms.arrange(RIGHT, buff=.12).move_to(at(0, -2.83))
    beat(354.1, .42, FadeIn(terms[0]))
    for j, e in enumerate(path):
        beat(354.75 + 1.12*j, .65, Indicate(edges[e], color=PAPER, scale_factor=1),
             FadeIn(terms[j+1]))
    half = cn("一条向上的路，给出一个不等式", 39).move_to(title)
    beat(358.5, .65, ReplacementTransform(gold_title, half))
    return half, Group(levels, lines, kept, *restored.values(), terms)


class LengthHasse(OrderSwap):
    end = HASSE_END

    def swap(self, beat):
        before, after, left, right, title, formula = super().swap(beat)
        self.count_pairs(beat, before, after, left, right, title, formula)
        self.read_graph(beat)

    def count_pairs(self, beat, before, after, left, right, title, formula):
        heading = cn("两条线有没有换左右？", 42).move_to(title)
        beat(232, .80, ReplacementTransform(title, heading), FadeOut(formula),
             *illuminate(before), *illuminate(after))
        dots = [Dot(radius=.088, color=PAPER).move_to(line.get_start()).set_z_index(4)
                for line in before[1][:2]]
        beat(235, .55, *illuminate(before, (1, 2)), *[FadeIn(d) for d in dots])
        beat(236.5, 1.8, *[MoveAlongPath(d, line) for d, line in zip(dots, before[1][:2])])
        rule = math(r"i<j,\quad w(i)>w(j)", 43, ROW).move_to(at(0, -1.62))
        beat(239, .65, *[FadeOut(d) for d in dots], FadeIn(rule))
        named = cn("逆序对", 43, NW).move_to(heading)
        beat(241, .65, ReplacementTransform(heading, named))
        count = cn("排列的长度：数有几对线交叉", 39).move_to(heading)
        beat(244.5, .68, ReplacementTransform(named, count))

        rows, totals = [], []
        for w, x in ((W, -3.35), (AFTER, 3.35)):
            pairs = inversions(w)
            rows.append(VGroup(*[pair_label(pair) for pair in pairs]).arrange(RIGHT, buff=.20)
                        .move_to(at(x, -1.50)))
            totals.append(math(rf"\ell({''.join(map(str, w))})={len(pairs)}", 43, SE)
                          .move_to(at(x, -2.32)))
        beat(249, .55, FadeOut(rule), FadeIn(rows[0][0]))
        beat(251.5, .55, *illuminate(before, (1, 3)), FadeIn(rows[0][1]))
        beat(253.3, .64, *illuminate(before), FadeIn(totals[0]))
        for k, pair in enumerate(inversions(AFTER)):
            beat(255.5+k*1.17, .48, *illuminate(after, pair), FadeIn(rows[1][k], shift=UP*.09))
        beat(261.4, .59, *illuminate(after), FadeIn(totals[1]))
        old = cn("再找第 1、2 条输入线", 40).move_to(count)
        beat(262.5, .72, ReplacementTransform(count, old), *illuminate(before, (1, 2)),
             *illuminate(after, (1, 2)), FadeOut(Group(*rows, *totals)))
        yes = cn("交叉", 35, SE).move_to(at(-3.35, -1.72))
        no = cn("不交叉", 35, NW).move_to(at(3.35, -1.72))
        beat(266.5, .65, FadeIn(yes))
        beat(269, .65, FadeIn(no))
        more = cn("交叉的总对数增加", 40).move_to(old)
        beat(273.5, .76, ReplacementTransform(old, more), FadeOut(yes), FadeOut(no),
             *illuminate(before), *illuminate(after), *[FadeIn(o) for o in totals])
        condition = math(r"i<j,\quad w(i)<w(j)", 37, QUIET).move_to(at(0, -1.40))
        beat(276.5, .64, *illuminate(before, (2, 4)), *illuminate(after, (2, 4)), FadeIn(condition))
        inequality = math(r"\ell(w)<\ell(w(i\,j))", 42, SE).move_to(condition)
        beat(280, .65, ReplacementTransform(condition, inequality))

        # The level ruler has no graph edges: a length jump is not a cover.
        tier_title = cn("按长度分层", 41).move_to(more)
        ruler = VGroup()
        for k in range(7):
            y = -2.57+k*.75
            ruler.add(stroke(-5.3, y, -3.52, y, GRID, 1.7),
                      math(str(k), 29, QUIET).move_to(at(-5.65, y)))
        def level_node(word, k):
            dot = Dot(at(-3.52, -2.57+k*.75), radius=.077, color=SE)
            return VGroup(dot, math(word, 40).next_to(dot, RIGHT, buff=.16))
        start, finish = level_node("3124", 2), level_node("3421", 5)
        note = cn("长度增加", 32, SE).move_to(at(2.85, .97))
        lens = math(r"2\longrightarrow 5", 55, SE).next_to(note, DOWN, buff=.20)
        money = cn("配对和不增", 32, NW).move_to(at(2.85, -1.05))
        beat(283.5, .86, FadeOut(Group(before, after, left, right, *totals, inequality)),
             ReplacementTransform(more, tier_title), FadeIn(ruler), FadeIn(start))
        beat(287.5, .74, FadeIn(finish, shift=UP*.20), FadeIn(note), FadeIn(lens))
        beat(290, .6, FadeIn(money))

    def read_graph(self, beat):
        nodes, edges, ruler = hasse_graph()
        path = (("123", "132"), ("132", "231"), ("231", "321"))
        title = cn("从一个排列出发", 42).move_to(at(0, 3.16))
        example = math("S_3", 42, ROW).move_to(at(3.23, 1.95))
        rule = cn("交换两个位置的搭档", 30).move_to(at(3.23, .90))
        guard = cn("长度严格增加", 29, NW).move_to(at(3.23, .17))
        beat(293, .95, FadeOut(Group(*self.mobjects)), FadeIn(title), FadeIn(ruler),
             FadeIn(nodes["123"]), FadeIn(example), FadeIn(rule))
        beat(296, .8, Create(edges[path[0]]), FadeIn(nodes["132"]), FadeIn(guard))
        beat(298.5, .8, Create(edges[path[1]]), FadeIn(nodes["231"]))
        nonadj = cn("这一步换第 1、3 位", 26, COL).move_to(at(3.23, -.95))
        beat(301, .75, Indicate(edges[path[1]], color=COL, scale_factor=1), FadeIn(nonadj))
        strong = cn("强 Bruhat 序", 43).move_to(title)
        beat(305, .67, ReplacementTransform(title, strong))
        beat(309, 1, Create(edges[path[2]]), FadeIn(nodes["321"]))
        beat(311.5, 1.5, LaggedStart(*[Indicate(nodes[b], color=SE, scale_factor=1.06)
                                         for _, b in path], lag_ratio=.45))
        full = cn("只连不能再拆的一步", 33, NW).move_to(at(3.1, .63))
        beat(315.5, .80, FadeOut(VGroup(rule, guard, nonadj)), FadeIn(full))
        others = [e for e in S3_EDGES if e not in path]
        beat(318, 1.70, FadeIn(nodes["213"]), FadeIn(nodes["312"]),
             LaggedStart(*[Create(edges[e]) for e in others], lag_ratio=.23))
        hasse = cn("强 Bruhat 序的 Hasse 图", 41).move_to(strong)
        covers = cn("六个排列，八条覆盖边", 26, QUIET).move_to(at(3.12, -.34))
        beat(323, .74, ReplacementTransform(strong, hasse), FadeIn(covers))
        graph = Group(ruler, *nodes.values(), *edges.values(), example)

        s4 = cn("同一个交换，在图上怎么走？", 40).move_to(hasse)
        single = VGroup(math("3124", 44), cn("交换第 2、4 位", 27, COL), math("3421", 44)
                        ).arrange(RIGHT, buff=.45).move_to(at(0, 2.13))
        xs = (-4.86, -1.62, 1.62, 4.86)
        stops, steps = [], []
        for k, w in enumerate(CHAIN):
            code = "".join(map(str, w))
            stop = VGroup(miniature(w, .37, .62), math(code, 43),
                          math(rf"\ell={len(inversions(w))}", 34, NW))
            stops.append(stop.arrange(DOWN, buff=.15).move_to(at(xs[k], -1.78+k*.68)))
            if k:
                steps.append(Arrow(stops[k-1].get_right(), stops[k].get_left(), buff=.15,
                                   color=SE, stroke_width=3, max_tip_length_to_length_ratio=.14))
        beat(329, .88, FadeOut(graph), FadeOut(full), FadeOut(covers),
             ReplacementTransform(hasse, s4), FadeIn(single), FadeIn(stops[0]), FadeIn(stops[3]))
        beat(335.5, .86, Create(steps[0]), FadeIn(stops[1], shift=UP*.09))
        beat(337.5, .86, Create(steps[1]), FadeIn(stops[2], shift=UP*.09))
        beat(339.5, .86, Create(steps[2]))
        half, s4_objects = s4_passage(beat, s4, single, stops, steps)
        question = cn("这张图会漏掉什么吗？", 42).move_to(half)
        beat(361.5, .7, ReplacementTransform(half, question), FadeOut(s4_objects), FadeIn(graph))
        all_ab = cn("对所有非降数组", 31, QUIET).move_to(at(3.18, .94))
        premise = math(r"F_{a,b}(u)\ge F_{a,b}(v)", 40, NW).move_to(at(3.18, .06))
        converse = cn("一定能从 u 向上走到 v 吗？", 29, SE).move_to(at(3.18, -1.19))
        beat(367, .68, FadeIn(all_ab))
        beat(373, .72, FadeIn(premise))
        beat(378.5, .72, FadeIn(converse, shift=UP*.1))


if __name__ == "__main__":
    render_rough(LengthHasse, CUES + REVERSAL_CUES + ORDER_CUES + SWAP_CUES + LENGTH_CUES
                 + HASSE_CUES, "rough-ch01-07")
