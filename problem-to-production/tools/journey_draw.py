"""
A small whiteboard-style diagram painter for the visual journey pictures.

The pictures copy the look of the banking agent workshop deck: a light grid, rounded boxes in a few
colours, thin blue arrows and a bold title with the question the picture answers. Each picture is
described in gen_journey.py as boxes, groups and arrows in logical pixels; this module paints them
with Pillow at a higher resolution so the PNG stays sharp on a projector.

Pillow is a maintainer tool here. Learners never need it: the PNG files are committed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont

SCALE = 1.25  # output pixels per logical pixel

# Fill and border for each kind of box. The legend uses the same names.
KINDS = {
    "user": ((255, 255, 255), (110, 160, 230)),
    "blue": ((214, 228, 251), (104, 150, 222)),
    "green": ((220, 245, 222), (63, 143, 85)),
    "llm": ((253, 236, 204), (226, 176, 92)),
    "grey": ((242, 242, 245), (140, 140, 150)),
    "doc": ((238, 230, 251), (134, 98, 210)),
    "gate": ((255, 234, 234), (206, 72, 72)),
    "white": ((255, 255, 255), (120, 120, 130)),
}

LEGEND_TEXT = {
    "user": "People",
    "blue": "Platform, security and operations",
    "green": "Agent code and tests you build",
    "llm": "Language models",
    "grey": "Existing systems and tools",
    "doc": "Documents you produce",
    "gate": "Gates, limits and failure cases",
}

INK = (34, 36, 44)
MUTED = (96, 100, 112)
ARROW = (98, 156, 228)
RED = (206, 72, 72)
TEAL = (20, 150, 130)
GRID_MINOR = (240, 242, 245)
GRID_MAJOR = (229, 232, 237)

_FONT_CANDIDATES = {
    "regular": ["/usr/share/fonts/opentype/inter/Inter-Regular.otf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/Library/Fonts/Arial.ttf", "C:/Windows/Fonts/arial.ttf"],
    "medium": ["/usr/share/fonts/opentype/inter/Inter-Medium.otf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
               "/Library/Fonts/Arial.ttf", "C:/Windows/Fonts/arial.ttf"],
    "bold": ["/usr/share/fonts/opentype/inter/Inter-Bold.otf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/Library/Fonts/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"],
}
_FONT_CACHE: dict = {}


def font(size: float, weight: str = "regular"):
    key = (round(size * SCALE), weight)
    if key not in _FONT_CACHE:
        for path in _FONT_CANDIDATES[weight]:
            if os.path.exists(path):
                _FONT_CACHE[key] = ImageFont.truetype(path, key[0])
                break
        else:
            _FONT_CACHE[key] = ImageFont.load_default(key[0])
    return _FONT_CACHE[key]


def wrap(text: str, fnt, width_px: float) -> list[str]:
    """Wrap text to a pixel width. Explicit newlines start a new line."""
    lines: list[str] = []
    for para in text.split("\n"):
        words = para.split(" ")
        line = ""
        for word in words:
            trial = word if not line else f"{line} {word}"
            if fnt.getlength(trial) <= width_px or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float

    def anchor(self, side: str) -> tuple[float, float]:
        cx, cy = self.x + self.w / 2, self.y + self.h / 2
        return {
            "t": (cx, self.y), "b": (cx, self.y + self.h),
            "l": (self.x, cy), "r": (self.x + self.w, cy),
            "c": (cx, cy),
        }[side[0]] if len(side) == 1 else self._offset(side)

    def _offset(self, side: str) -> tuple[float, float]:
        # "t30" means 30% along the top edge from the left; "l70" means 70% down the left edge.
        edge, pct = side[0], float(side[1:]) / 100
        if edge in "tb":
            y = self.y if edge == "t" else self.y + self.h
            return (self.x + self.w * pct, y)
        x = self.x if edge == "l" else self.x + self.w
        return (x, self.y + self.h * pct)


@dataclass
class Picture:
    width: int
    height: int
    title: str
    subtitle: str = ""
    phase: int | None = None  # 1 to 8 draws the progress strip
    footer: str = "Problem to Production  |  Brightly Bank worked example"
    rects: dict = field(default_factory=dict)
    _groups: list = field(default_factory=list)
    _arrows: list = field(default_factory=list)
    _boxes: list = field(default_factory=list)
    _top: list = field(default_factory=list)
    used_kinds: set = field(default_factory=set)
    show_legend: bool = True

    # ----- description API (logical pixels) -----

    def box(self, key, x, y, w, h, text, kind="green", new=False, size=16, weight="medium",
            dashed=False, thick=False, badge=None, align="center"):
        self.rects[key] = Rect(x, y, w, h)
        self.used_kinds.add(kind)
        self._boxes.append(("box", key, text, kind, new, size, weight, dashed, thick, badge, align))
        return self.rects[key]

    def cylinder(self, key, x, y, w, h, text, kind="blue", new=False, size=16):
        self.rects[key] = Rect(x, y, w, h)
        self.used_kinds.add(kind)
        self._boxes.append(("cyl", key, text, kind, new, size))
        return self.rects[key]

    def group(self, key, x, y, w, h, label="", color=TEAL, dashed=True, fill=None, label_size=16):
        self.rects[key] = Rect(x, y, w, h)
        self._groups.append((key, label, color, dashed, fill, label_size))
        return self.rects[key]

    def arrow(self, a, a_side, b, b_side, label="", via=None, dashed=False, color=ARROW, both=False,
              label_at=0.5, label_size=13):
        self._arrows.append((a, a_side, b, b_side, label, via, dashed, color, both, label_at, label_size))

    def text(self, x, y, text, size=15, weight="regular", color=INK, width=None, align="left"):
        self._top.append(("text", x, y, text, size, weight, color, width, align))

    def gate(self, y, text, h=64):
        """The exit gate bar across the bottom of a phase picture."""
        self.box(f"gate@{y}", 40, y, self.width - 80, h, text, kind="gate", size=17, weight="medium",
                 thick=True)

    def custom(self, fn):
        """Paint something by hand: fn(draw, s) where s(v) converts logical to output pixels."""
        self._top.append(("custom", fn))

    # ----- painting -----

    def save(self, path: str, legend: bool = True) -> None:
        # Grow the canvas so the legend and footer never overlap the lowest box.
        lowest = max((r.y + r.h for r in self.rects.values()), default=0)
        self.height = max(self.height, int(lowest + 90))
        w, h = int(self.width * SCALE), int(self.height * SCALE)
        img = Image.new("RGB", (w, h), (255, 255, 255))
        d = ImageDraw.Draw(img)
        self._grid(d, w, h)
        self._header(d)
        for g in self._groups:
            self._paint_group(d, *g)
        for a in self._arrows:
            self._paint_arrow(d, *a)
        for b in self._boxes:
            if b[0] == "box":
                self._paint_box(d, *b[1:])
            else:
                self._paint_cylinder(d, *b[1:])
        for item in self._top:
            if item[0] == "text":
                self._paint_text(d, *item[1:])
            else:
                item[1](d, s)
        if legend and self.show_legend:
            self._legend(d)
        d.text((s(40), s(self.height - 28)), self.footer, font=font(12), fill=MUTED)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.save(path, optimize=True)

    def _grid(self, d, w, h):
        step = int(20 * SCALE)
        for i, x in enumerate(range(0, w, step)):
            d.line([(x, 0), (x, h)], fill=GRID_MAJOR if i % 5 == 0 else GRID_MINOR, width=1)
        for i, y in enumerate(range(0, h, step)):
            d.line([(0, y), (w, y)], fill=GRID_MAJOR if i % 5 == 0 else GRID_MINOR, width=1)

    def _header(self, d):
        d.text((s(40), s(26)), self.title, font=font(28, "bold"), fill=INK)
        if self.subtitle:
            for i, line in enumerate(wrap(self.subtitle, font(19), s(1100))):
                d.text((s(40), s(68 + i * 25)), line, font=font(19), fill=INK)
        if self.phase:
            self._progress(d)

    def _progress(self, d):
        x0 = self.width - 40 - 8 * 34
        d.text((s(x0), s(22)), "Phase", font=font(12, "medium"), fill=MUTED)
        for i in range(1, 9):
            cx, cy = x0 + (i - 1) * 34 + 13, 56
            if i < self.phase:
                fill, outline, ink = KINDS["green"][0], KINDS["green"][1], INK
            elif i == self.phase:
                fill, outline, ink = TEAL, TEAL, (255, 255, 255)
            else:
                fill, outline, ink = (255, 255, 255), (190, 192, 200), MUTED
            d.ellipse([s(cx - 13), s(cy - 13), s(cx + 13), s(cy + 13)], fill=fill, outline=outline,
                      width=max(1, s(1.5)))
            _center_text(d, str(i), (s(cx), s(cy)), font(13, "bold"), ink)

    def _paint_group(self, d, key, label, color, dashed, fill, label_size):
        r = self.rects[key]
        box = [s(r.x), s(r.y), s(r.x + r.w), s(r.y + r.h)]
        if fill:
            d.rounded_rectangle(box, radius=s(10), fill=fill)
        if dashed:
            _dashed_rect(d, box, color, s(2), s(8), s(6))
        else:
            d.rounded_rectangle(box, radius=s(10), outline=color, width=s(2))
        if label:
            f = font(label_size, "bold")
            tw = f.getlength(label)
            pad = s(6)
            lx, ly = s(r.x + 14), s(r.y) - s(label_size) * 0.65
            d.rectangle([lx - pad, ly - s(2), lx + tw + pad, ly + s(label_size) * 1.3], fill=(255, 255, 255))
            d.text((lx, ly), label, font=f, fill=color if color != TEAL else (16, 120, 104))

    def _paint_box(self, d, key, text, kind, new, size, weight, dashed, thick, badge, align):
        r = self.rects[key]
        fill, border = KINDS[kind]
        box = [s(r.x), s(r.y), s(r.x + r.w), s(r.y + r.h)]
        d.rounded_rectangle(box, radius=s(8), fill=fill)
        width = s(3) if thick else s(1.8)
        if dashed:
            _dashed_rect(d, box, border, width, s(7), s(5))
        else:
            d.rounded_rectangle(box, radius=s(8), outline=border, width=width)
        _box_text(d, r, text, size, weight, align)
        if new:
            _pill(d, s(r.x + r.w - 46), s(r.y - 11), "NEW", TEAL)
        if badge:
            label, color = badge
            f = font(11, "bold")
            _pill(d, s(r.x + 8), s(r.y - 11), label, color, f)

    def _paint_cylinder(self, d, key, text, kind, new, size):
        r = self.rects[key]
        fill, border = KINDS[kind]
        eh = min(24, r.h * 0.28)
        x0, x1 = s(r.x), s(r.x + r.w)
        top, bot = s(r.y), s(r.y + r.h)
        d.rectangle([x0, top + s(eh / 2), x1, bot - s(eh / 2)], fill=fill)
        d.ellipse([x0, bot - s(eh), x1, bot], fill=fill, outline=border, width=s(1.8))
        d.rectangle([x0 + s(1), top + s(eh / 2), x1 - s(1), bot - s(eh / 2)], fill=fill)
        d.line([(x0, top + s(eh / 2)), (x0, bot - s(eh / 2))], fill=border, width=s(1.8))
        d.line([(x1, top + s(eh / 2)), (x1, bot - s(eh / 2))], fill=border, width=s(1.8))
        d.ellipse([x0, top, x1, top + s(eh)], fill=fill, outline=border, width=s(1.8))
        inner = Rect(r.x, r.y + eh * 0.8, r.w, r.h - eh)
        _box_text(d, inner, text, size, "medium", "center")
        if new:
            _pill(d, s(r.x + r.w - 46), s(r.y - 8), "NEW", TEAL)

    def _paint_arrow(self, d, a, a_side, b, b_side, label, via, dashed, color, both, label_at,
                     label_size):
        p1 = self.rects[a].anchor(a_side)
        p2 = self.rects[b].anchor(b_side)
        pts = [p1] + (list(via) if via else _route(p1, a_side[0], p2, b_side[0])) + [p2]
        spts = [(s(x), s(y)) for x, y in pts]
        width = s(2)
        for i in range(len(spts) - 1):
            if dashed:
                _dashed_line(d, spts[i], spts[i + 1], color, width, s(7), s(5))
            else:
                d.line([spts[i], spts[i + 1]], fill=color, width=width)
        _arrow_head(d, spts[-2], spts[-1], color)
        if both:
            _arrow_head(d, spts[1], spts[0], color)
        if label:
            # Put the label on the longest segment.
            seg = max(range(len(pts) - 1), key=lambda i: _dist(pts[i], pts[i + 1]))
            (x1, y1), (x2, y2) = pts[seg], pts[seg + 1]
            lx, ly = x1 + (x2 - x1) * label_at, y1 + (y2 - y1) * label_at
            f = font(label_size, "bold")
            lines = label.split("\n")
            tw = max(f.getlength(t) for t in lines)
            lh = s(label_size) * 1.25
            th = lh * len(lines)
            cx, cy = s(lx), s(ly)
            d.rectangle([cx - tw / 2 - s(4), cy - th / 2 - s(2), cx + tw / 2 + s(4), cy + th / 2 + s(2)],
                        fill=(255, 255, 255))
            for i, t in enumerate(lines):
                d.text((cx - f.getlength(t) / 2, cy - th / 2 + i * lh), t, font=f, fill=INK)

    def _paint_text(self, d, x, y, text, size, weight, color, width, align):
        f = font(size, weight)
        lines = wrap(text, f, s(width)) if width else text.split("\n")
        lh = s(size) * 1.32
        for i, line in enumerate(lines):
            tx = s(x)
            if align == "center" and width:
                tx = s(x) + (s(width) - f.getlength(line)) / 2
            d.text((tx, s(y) + i * lh), line, font=f, fill=color)

    def _legend(self, d):
        kinds = [k for k in LEGEND_TEXT if k in self.used_kinds]
        if not kinds:
            return
        f = font(12)
        x = 40
        y = self.height - 54
        for k in kinds:
            fill, border = KINDS[k]
            d.rounded_rectangle([s(x), s(y), s(x + 18), s(y + 14)], radius=s(3), fill=fill, outline=border,
                                width=s(1.5))
            d.text((s(x + 24), s(y - 1)), LEGEND_TEXT[k], font=f, fill=MUTED)
            x += 24 + f.getlength(LEGEND_TEXT[k]) / SCALE + 22
        if any(b[0] == "box" and b[4] for b in self._boxes) or any(b[0] == "cyl" and b[4] for b in self._boxes):
            _pill(d, s(x), s(y - 1), "NEW", TEAL)
            d.text((s(x + 46), s(y - 1)), "Added in this phase", font=f, fill=MUTED)


# ----- helpers -----

def s(v: float) -> int:
    return int(round(v * SCALE))


def _dist(p, q):
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def _route(p1, side1, p2, side2):
    """Orthogonal route between two anchors: straight, one elbow or two elbows."""
    (x1, y1), (x2, y2) = p1, p2
    vertical1, vertical2 = side1 in "tb", side2 in "tb"
    if vertical1 and vertical2:
        if abs(x1 - x2) < 1:
            return []
        my = (y1 + y2) / 2
        return [(x1, my), (x2, my)]
    if not vertical1 and not vertical2:
        if abs(y1 - y2) < 1:
            return []
        mx = (x1 + x2) / 2
        return [(mx, y1), (mx, y2)]
    if vertical1:
        return [(x1, y2)]
    return [(x2, y1)]


def _arrow_head(d, p_from, p_to, color):
    import math

    (x1, y1), (x2, y2) = p_from, p_to
    ang = math.atan2(y2 - y1, x2 - x1)
    size = s(10)
    left = (x2 - size * math.cos(ang - 0.42), y2 - size * math.sin(ang - 0.42))
    right = (x2 - size * math.cos(ang + 0.42), y2 - size * math.sin(ang + 0.42))
    d.polygon([p_to, left, right], fill=color)


def _dashed_line(d, p1, p2, color, width, dash, gap):
    import math

    (x1, y1), (x2, y2) = p1, p2
    length = math.hypot(x2 - x1, y2 - y1)
    if length == 0:
        return
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    pos = 0.0
    while pos < length:
        end = min(pos + dash, length)
        d.line([(x1 + ux * pos, y1 + uy * pos), (x1 + ux * end, y1 + uy * end)], fill=color, width=width)
        pos = end + gap


def _dashed_rect(d, box, color, width, dash, gap):
    x0, y0, x1, y1 = box
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        _dashed_line(d, p, q, color, width, dash, gap)


def _center_text(d, text, center, fnt, color):
    cx, cy = center
    bbox = d.textbbox((0, 0), text, font=fnt)
    d.text((cx - (bbox[2] - bbox[0]) / 2 - bbox[0], cy - (bbox[3] - bbox[1]) / 2 - bbox[1]), text,
           font=fnt, fill=color)


def _pill(d, x, y, text, color, fnt=None):
    fnt = fnt or font(11, "bold")
    tw = fnt.getlength(text)
    d.rounded_rectangle([x, y, x + tw + s(14), y + s(20)], radius=s(10), fill=color)
    _center_text(d, text, (x + (tw + s(14)) / 2, y + s(10)), fnt, (255, 255, 255))


def _box_text(d, r: Rect, text: str, size, weight, align):
    """First line in the given weight, the rest regular; centred vertically."""
    pad = 12
    first, _, rest = text.partition("\n")
    f1 = font(size, weight)
    f2 = font(size - 2.5)
    lines = [(ln, f1) for ln in wrap(first, f1, s(r.w - 2 * pad))]
    if rest:
        lines += [(ln, f2) for ln in wrap(rest, f2, s(r.w - 2 * pad))]
    heights = [fnt.size * 1.28 for _, fnt in lines]
    total = sum(heights)
    y = s(r.y + r.h / 2) - total / 2
    for (ln, fnt), lh in zip(lines, heights):
        tw = fnt.getlength(ln)
        x = s(r.x + r.w / 2) - tw / 2 if align == "center" else s(r.x + pad)
        d.text((x, y), ln, font=fnt, fill=INK)
        y += lh
