"""Eight-second trace on the exact full-graph plate from the voiced S4 scene."""

from pathlib import Path

import numpy as np
from manim import (Dot, Line, Rectangle, Scene, VGroup,
                   UpdateFromAlphaFunc, linear, tempconfig)

from length_hasse_rough import CHAIN, S4_ROWS, s4_covers
from opening_rough import at
from v05_style import SE


SECONDS = 8
ARRIVALS = (.60, 1.86, 3.98, 5.50)
WORDS = tuple("".join(map(str, w)) for w in CHAIN)
WARM = "#FFF2C4"


def center(w):
    k, row = next((k, r) for k, r in enumerate(S4_ROWS) if w in r)
    return at((row.index(w)-(len(row)-1)/2)*1.90, -2.13+.74*k)


def visible_segment(a, b):
    # Only the exposed part of the edge: the tracer never crosses a digit.
    v = b-a
    frac = 1/max(abs(v[0])/.403, abs(v[1])/.204)
    return a+frac*v, b-frac*v


class Interlude(Scene):
    def construct(self):
        if not set(zip(WORDS, WORDS[1:])) <= set(s4_covers()):
            raise ValueError("The trace must follow three covers.")
        self.camera.background_image = str(self.plate)
        self.camera.init_background()
        nodes = [center(w) for w in WORDS]
        rings = [Rectangle(width=.83, height=.41, color=WARM, stroke_width=3).move_to(p) for p in nodes]
        segments = [visible_segment(a, b) for a, b in zip(nodes, nodes[1:])]
        lines = [Line(a, b, color=WARM, stroke_width=4.4) for a, b in segments]
        glow = Dot(radius=.088, color=SE)
        tip = Dot(radius=.038, color=WARM)
        shapes = VGroup(*lines, *rings, glow, tip)

        def draw(_, alpha):
            t = SECONDS*alpha
            glow.set_opacity(0)
            tip.set_opacity(0)
            for ring, hit in zip(rings, ARRIVALS):
                u = np.clip((t-hit+.22)/1.25, 0, 1)
                ring.set_stroke(opacity=.94*np.sin(np.pi*u)**2)
            for j, (line, (a, b)) in enumerate(zip(lines, segments)):
                start, end = ARRIVALS[j]+.29, ARRIVALS[j+1]
                u = np.clip((t-start)/(end-start), 0, 1)
                u = u*u*(3-2*u)
                p = a+(b-a)*u
                line.put_start_and_end_on(a, a+(b-a)*max(.001, u))
                light = np.clip((t-start)/.17, 0, 1)*np.clip((end+1.45-t)/1.45, 0, 1)
                line.set_stroke(opacity=.88*light)
                if start < t < end:
                    pulse = min(1, (t-start)/.13, (end-t)/.13)
                    glow.move_to(p).set_opacity(.26*pulse)
                    tip.move_to(p).set_opacity(pulse)
        draw(shapes, 0)
        self.add(shapes)
        self.play(UpdateFromAlphaFunc(shapes, draw), run_time=SECONDS, rate_func=linear)


def render(plate, temp):
    with tempconfig(dict(media_dir=str(temp), pixel_width=1280, pixel_height=720, frame_rate=24,
                         frame_width=1280/90, frame_height=8, renderer="cairo", disable_caching=True,
                         progress_bar="none", verbosity="ERROR", notify_outdated_version=False)):
        scene = Interlude()
        scene.plate = plate
        scene.render()
        return Path(scene.renderer.file_writer.movie_file_path)
