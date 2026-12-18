# -*- coding: utf-8 -*-
"""Renders one guide video from a script JSON (format: README.md / SPEC.md), in the v2 look of design.py.

  python3 render.py <script.json> --img <screenshots dir> --aud <narration dir> --out <file.mp4>
  python3 render.py <script.json> --img ... --still 4 [--at 3.5] --out frame.png     (one frame for checks)

Narration: <aud>/<id>-<n>.mp3 for scene n (0-based); <aud>/<n>.mp3 is accepted too. A scene lasts
lead + narration + tail (design.TIMING; "dur" in a scene overrides). --silent renders without narration,
using each scene's "dur" or an estimate from the "say" text. Output: 1920x1080, 30 fps, H.264 CRF 18 + AAC,
plus <out>-poster.jpg (the title card).
"""
import argparse, json, os, subprocess, sys, tempfile, math, shutil
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

T = D.TIMING
W, H, FPS = D.W, D.H, D.FPS


# ======================================================================= helpers
class Sprite:
    """An RGBA picture at a position, revealed at t0 (fade + slide up)."""
    def __init__(self, im, xy, t0=None, dur=T["reveal_dur"], dy=T["reveal_dy"]):
        self.im, self.xy, self.t0, self.dur, self.dy = im, xy, t0, dur, dy

    def draw(self, frame, t):
        if self.t0 is None:
            D.paste_rgba(frame, self.im, self.xy)
            return
        p = (t - self.t0) / self.dur
        if p <= 0:
            return
        a = min(1.0, p)
        off = self.dy * (1 - D.ease_out_sine(p))
        D.paste_rgba(frame, self.im, (self.xy[0], self.xy[1] + off), a)

    def done(self, t):
        return self.t0 is None or t >= self.t0 + self.dur


def _layer_bbox(lay):
    bb = lay.getbbox()
    return lay.crop(bb), (bb[0], bb[1])


def _sprite(lay, t0):
    im, xy = _layer_bbox(lay)
    return Sprite(im, xy, t0)


def _items(v):
    """Card items: 'emoji **label:** text' strings or {"icon"/"emoji", "text"} dicts."""
    out = []
    for it in v.get("items", []):
        if isinstance(it, dict):
            out.append((it.get("icon") or it.get("emoji"), it.get("text", it.get("t", ""))))
        else:
            tok, _, rest = it.partition(" ")
            if D.is_emoji(tok):
                out.append((tok, rest))
            else:
                out.append((None, it))
    return out


def _icon(icon, size_emoji, size_logo):
    if not icon:
        return None
    if D.is_emoji(icon):
        return D.emoji_img(icon, size_emoji)
    return D.icon_img(icon, size_logo)


# ======================================================================= visuals
class Static:
    def __init__(self, im, fin=0.0, fout=0.0, dur=0.0, color=(0, 0, 0)):
        self.im, self.fin, self.fout, self.dur, self.color = im, fin, fout, dur, color

    def frame(self, t):
        a = 0.0
        if self.fin and t < self.fin:
            a = 1 - t / self.fin
        if self.fout and t > self.dur - self.fout:
            a = max(a, (t - (self.dur - self.fout)) / self.fout)
        return D.fade(self.im, self.color, a)

    def static_after(self):
        return self.fin if not self.fout else None


class Layered:
    """Scene background + caption + revealed sprites."""
    def __init__(self, cap, sprites):
        self.base = D.caption(D.scene_bg().convert("RGBA"), cap)
        self.sprites = sprites

    def frame(self, t):
        f = self.base.copy()
        for s in self.sprites:
            s.draw(f, t)
        return f.convert("RGB")

    def static_after(self):
        return max([s.t0 + s.dur for s in self.sprites if s.t0 is not None] + [0])


def card_visual(v, cap):
    c = D.CARD
    items = _items(v)
    kicker = v.get("kicker")
    size = c["size"] if len(items) >= 4 else c["size_few"]
    em = size / c["size"]  # text paddings are em-based in the original layout
    pad_l, text_gap = c["pad_l"] * em, c["text_gap"] * em
    fixed = pad_l + text_gap + c["tile"] + c["tile_inset"] + c["edge"]
    natural = max(D.rich_width(D.parse_rich(t, c["weight"], c["label_weight"]), size) for _, t in items)
    cw = int(round(min(c["w_max"], max(c["w"], natural + fixed))))
    x0 = (W - cw) // 2
    x1 = x0 + cw
    inner_r = x1 - c["edge"]
    tile_x1 = inner_r - c["tile_inset"]
    tile_x0 = tile_x1 - c["tile"]
    text_r = tile_x0 - text_gap
    text_maxw = text_r - (x0 + pad_l) + 2  # +2: rounding of the card width must not wrap the longest line
    # wrap
    rows = []
    for icon, text in items:
        runs = D.parse_rich(text, c["weight"], c["label_weight"])
        lines = D.wrap_rich(runs, size, text_maxw)
        h = max(c["row_h"], c["row_h"] + (len(lines) - 1) * c["line"])
        rows.append((icon, lines, h))
    total = sum(r[2] for r in rows) + c["gap"] * (len(rows) - 1)
    if kicker:
        total += c["kicker_h"] + c["kicker_gap"]
    y = round(D.CONTENT_CY - total / 2)
    sprites, k = [], 0
    t0 = T["reveal_start"]
    if kicker:
        kw, _ = D.text_size(kicker, c["kicker_weight"], c["kicker_size"])
        kw = int(round(kw + 2 * c["kicker_pad"]))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        kx0 = x1 - kw
        sh, m = D.shadow((kw, c["kicker_h"]), c["kicker_h"] // 2, 20, 0.28, D.BLUE)
        D.paste_rgba(lay, sh, (kx0 - m, y - m + 8))
        g = D.hgrad((kw, c["kicker_h"]), D.BLUE, D.VIOLET).convert("RGBA")
        g.putalpha(D.rounded_mask((kw, c["kicker_h"]), c["kicker_h"] // 2, 3))
        D.paste_rgba(lay, g, (kx0, y))
        D.draw_text(lay, (x1 - c["kicker_pad"], y + c["kicker_h"] / 2), kicker, c["kicker_weight"], c["kicker_size"],
                    D.WHITE, anchor="rm")
        sprites.append(_sprite(lay, t0 + k * T["card_stagger"]))
        k += 1
        y += c["kicker_h"] + c["kicker_gap"]
    for i, (icon, lines, h) in enumerate(rows):
        acc = D.ACCENTS[i % len(D.ACCENTS)]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh, m = D.shadow((cw, h), c["r"], c["sh_blur"], c["sh_opacity"])
        D.paste_rgba(lay, sh, (x0 - m, y - m + 10))
        D.paste_rgba(lay, _edge_card((cw, h), c["r"], c["edge"], acc), (x0, y))
        # icon tile
        ty = y + (h - c["tile"]) / 2
        tint = tuple(int(255 - 0.12 * (255 - v_)) for v_ in acc)
        D.box(lay, (tile_x0, ty, tile_x1, ty + c["tile"]), c["tile_r"], tint)
        ic = _icon(icon, c["emoji"], c["icon"])
        if ic is not None:
            D.paste_rgba(lay, ic, (tile_x0 + (c["tile"] - ic.width) / 2, ty + (c["tile"] - ic.height) / 2))
        # text
        ly = y + h / 2 - (len(lines) - 1) * c["line"] / 2
        for ln in lines:
            _draw_runs_mid(lay, text_r, ly, ln, size, D.INK, D.NAVY)
            ly += c["line"]
        sprites.append(_sprite(lay, t0 + k * T["card_stagger"]))
        k += 1
        y += h + c["gap"]
    return Layered(cap, sprites)


def _draw_runs_mid(img, x_right, y_mid, runs, size, fill, bold_fill):
    d = ImageDraw.Draw(img)
    x = x_right
    for t, w in runs:
        f = D.font(w, size)
        adv = f.getlength(t, direction="rtl")
        d.text((x, y_mid + D.TEXT_DY * size), t, font=f, fill=bold_fill if w >= 600 else fill, anchor="rm",
               direction="rtl")
        x -= adv


def _edge_card(size, r, edge, acc):
    """White rounded card with a coloured right border (CSS border-right on a rounded box)."""
    w, h = size
    s = 3
    outer = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(outer).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, fill=255)
    inner = Image.new("L", (w * s, h * s), 0)
    di = ImageDraw.Draw(inner)
    iw = (w - edge) * s
    rx, ry = max(1, (r - edge)) * s, r * s
    di.rectangle((r * s, 0, iw - rx, h * s), fill=255)
    di.rectangle((0, r * s, iw, h * s - r * s), fill=255)
    di.ellipse((0, 0, 2 * r * s, 2 * r * s), fill=255)
    di.ellipse((0, h * s - 2 * r * s, 2 * r * s, h * s), fill=255)
    di.ellipse((iw - 2 * rx, 0, iw, 2 * ry), fill=255)
    di.ellipse((iw - 2 * rx, h * s - 2 * ry, iw, h * s), fill=255)
    di.rectangle((iw - rx, ry, iw, h * s - ry), fill=255)
    di.rectangle((r * s, 0, iw - rx, h * s), fill=255)
    outer = outer.resize((w, h), Image.LANCZOS)
    inner = inner.resize((w, h), Image.LANCZOS)
    # hairline lavender border around the white part (measured ~ (199,193,229) on the card's edge)
    ring = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, outline=255, width=int(1.5 * s))
    ring = ImageChops.multiply(ring.resize((w, h), Image.LANCZOS), inner).point(lambda v: int(v * 0.75))
    im = Image.new("RGBA", (w, h), acc + (255,))
    white = Image.new("RGBA", (w, h), D.WHITE + (255,))
    im.paste(white, (0, 0), inner)
    im.paste(Image.new("RGBA", (w, h), D.CARD_BORDER + (255,)), (0, 0), ring)
    im.putalpha(outer)
    return im


def compare_visual(v, cap):
    c = D.COMPARE
    cols = [v["right"], v["left"]]
    grads = [(D.BLUE, D.VIOLET), (D.VIOLET, D.PINK)]
    x_right = [W // 2 + c["gap"] // 2 + c["w"], W // 2 - c["gap"] // 2]
    text_w = min(c["item_w"], c["w"] - c["check_pad"] - c["check"] - c["text_gap"] - c["head_pad"])
    laid = []
    for col in cols:
        items = []
        for it in col.get("items", []):
            runs = D.parse_rich(it, c["weight"], 700)
            items.append(D.wrap_rich(runs, c["size"], text_w))
        bh = c["body_top"] + sum(len(l) * c["line"] for l in items) + c["item_gap"] * max(0, len(items) - 1) + c["body_bottom"]
        laid.append(items)
        col["_bh"] = bh
    body_h = max(col["_bh"] for col in cols)
    ph = c["head_h"] + body_h
    y0 = round(D.CONTENT_CY - ph / 2)
    sprites = []
    for k, (col, items) in enumerate(zip(cols, laid)):
        xr = x_right[k]
        x0 = xr - c["w"]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh, m = D.shadow((c["w"], ph), c["r"], 34, 0.16)
        D.paste_rgba(lay, sh, (x0 - m, y0 - m + 12))
        panel = Image.new("RGBA", (c["w"], ph), D.WHITE + (255,))
        panel.paste(D.hgrad((c["w"], c["head_h"]), *grads[k]), (0, 0))
        panel.putalpha(D.rounded_mask((c["w"], ph), c["r"], 3))
        D.paste_rgba(lay, panel, (x0, y0))
        tx = xr - c["head_pad"]
        cy = y0 + c["head_h"] / 2
        if col.get("icon"):
            s = c["icon_tile"]
            D.box(lay, (tx - s, cy - s / 2, tx, cy + s / 2), 20, D.WHITE, sh=dict(dy=6, blur=14, opacity=0.18, color=(30, 10, 90)))
            lg = _icon(col["icon"], 56, 60)
            D.paste_rgba(lay, lg, (tx - s + (s - lg.width) / 2, cy - lg.height / 2))
            tx -= s + c["icon_gap"]
        D.draw_text(lay, (tx, cy), col["h"], c["head_weight"], c["head_size"], D.WHITE, anchor="rm")
        ly = y0 + c["head_h"] + c["body_top"]
        for lines in items:
            cyc = ly + c["line"] / 2 + D.CHECK_DY
            _check(lay, (xr - c["check_pad"] - c["check"] / 2, cyc), c["check"])
            for ln in lines:
                _draw_runs_mid(lay, xr - c["check_pad"] - c["check"] - c["text_gap"], ly + c["line"] / 2, ln, c["size"], D.INK, D.NAVY)
                ly += c["line"]
            ly += c["item_gap"]
        sprites.append(_sprite(lay, T["reveal_start"] + k * T["compare_stagger"]))
    return Layered(cap, sprites)


def _check(img, centre, dia):
    s = 4
    n = int(dia * s)
    m = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(m)
    d.ellipse((0, 0, n - 1, n - 1), fill=D.GREEN + (255,))
    pts = [(0.28 * n, 0.52 * n), (0.44 * n, 0.67 * n), (0.73 * n, 0.36 * n)]
    d.line(pts, fill=(255, 255, 255, 255), width=int(0.105 * n), joint="curve")
    for p in (pts[0], pts[2]):
        rr = 0.0525 * n
        d.ellipse((p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr), fill=(255, 255, 255, 255))
    m = m.resize((dia, dia), Image.LANCZOS)
    D.paste_rgba(img, m, (centre[0] - dia / 2, centre[1] - dia / 2))


DEFAULT_MODULES = [
    {"h": "יסודות", "col": 0, "items": [[1, "היכרות עם Copilot"], [2, "המסך הראשי והתמצאות"], [3, "שיחה עם Copilot"]]},
    {"h": "עיון", "col": 0, "items": [[14, "מילון, שינויים צפויים ומקורות"]]},
    {"h": "כלים באפליקציית Copilot", "col": 1, "items": [[4, "חיפוש וספרייה"], [5, "סוכנים"], [6, "סביבות עבודה"],
                                                          [7, "משימות מתוזמנות"], [8, "התאמה אישית והגדרות"]]},
    {"h": "תוכנות Office ותקשורת", "col": 2, "items": [["of-excel", "תוכנת Excel"], ["of-ppt", "תוכנת PowerPoint"],
                                                        ["of-word", "תוכנת Word"], ["of-outlook", "תוכנת Outlook"],
                                                        ["of-teams", "תוכנת Teams"]]},
]


def modules_visual(v, cap):
    m = D.MODULES
    groups = v.get("groups") or DEFAULT_MODULES
    ncol = max(g.get("col", 0) for g in groups) + 1
    cols = [[g for g in groups if g.get("col", 0) == i] for i in range(ncol)]

    def gh(g):
        return m["head_block"] + (len(g["items"]) - 1) * m["pitch"] + m["tail"]

    def gw(g):
        ws = [D.text_size(g["h"], m["head_weight"], m["head_size"])[0]]
        ws += [D.text_size(t, m["weight"], m["size"])[0] + m["gap"] + m["num"] for _, t in g["items"]]
        return max(ws) + 2 * m["pad"]
    widths = [max(gw(g) for g in col) for col in cols]
    heights = [sum(gh(g) for g in col) + m["vgap"] * (len(col) - 1) for col in cols]
    gridh = max(heights)
    gap = (m["span"][1] - m["span"][0] - sum(widths)) / max(1, ncol - 1)
    y_top = round(D.CONTENT_CY - gridh / 2)
    sprites = []
    xr = m["span"][1]
    for ci, col in enumerate(cols):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        x0 = round(xr - widths[ci])
        y = y_top
        for gi, g in enumerate(col):
            h = gh(g)
            if gi == len(col) - 1:
                h = y_top + gridh - y  # last group stretches to the grid's height
            ca, cb = (D.BLUE, D.VIOLET) if g is groups[0] else (D.VIOLET, D.PINK)
            D.box(lay, (x0, y, round(xr), y + h), m["r"], D.WHITE, sh=dict(dy=12, blur=30, opacity=0.15))
            D.draw_text(lay, (xr - m["pad"], y + m["head_y"]), g["h"], m["head_weight"], m["head_size"], D.NAVY, anchor="rm")
            bw = m["bar"][0]
            bar = D.hgrad((bw, m["bar"][1]), cb, ca).convert("RGBA")
            bar.putalpha(D.rounded_mask((bw, m["bar"][1]), m["bar"][1] // 2, 3))
            D.paste_rgba(lay, bar, (xr - m["pad"] - bw, y + m["bar_y"]))
            cy = y + m["head_block"]
            for key, text in g["items"]:
                cx = xr - m["pad"] - m["num"] / 2
                if isinstance(key, int) or str(key).isdigit():
                    _num(lay, (cx, cy), m["num"], str(key), ca, cb)
                else:
                    s = m["num"]
                    D.box(lay, (cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), 16, D.WHITE)
                    _outline(lay, (cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), 16, (226, 224, 236))
                    lg = D.icon_img(key, m["icon"])
                    D.paste_rgba(lay, lg, (cx - lg.width / 2, cy - lg.height / 2))
                D.draw_text(lay, (xr - m["pad"] - m["num"] - m["gap"], cy), text, m["weight"],
                            m["size"], D.NAVY, anchor="rm")
                cy += m["pitch"]
            y += h + m["vgap"]
        sprites.append(_sprite(lay, T["reveal_start"] + ci * T["modules_stagger"]))
        xr = x0 - gap
    return Layered(cap, sprites)


def _outline(img, rect, r, col):
    s = 3
    x0, y0, x1, y1 = rect
    w, h = int(round(x1 - x0)), int(round(y1 - y0))
    m = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, outline=255, width=2 * s)
    m = m.resize((w, h), Image.LANCZOS)
    lay = Image.new("RGBA", (w, h), col + (0,))
    lay.putalpha(m)
    D.paste_rgba(img, lay, (x0, y0))


def _num(img, centre, dia, text, ca, cb):
    s = 3
    n = dia * s
    g = Image.new("RGB", (n, n))
    yy, xx = np.mgrid[0:n, 0:n] / n
    t = ((xx + yy) / 2)[..., None]
    arr = np.array(ca, float) * (1 - t) + np.array(cb, float) * t
    g = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
    mk = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mk).ellipse((0, 0, n - 1, n - 1), fill=255)
    g.putalpha(mk)
    g = g.resize((dia, dia), Image.LANCZOS)
    D.paste_rgba(img, g, (centre[0] - dia / 2, centre[1] - dia / 2))
    D.draw_text(img, (centre[0], centre[1]), text, 700, D.MODULES["num_size"],
                D.WHITE, anchor="mm")


# ----------------------------------------------------------------------- screenshot window: shot / route
def _load_img(img_dir, name):
    for ext in ("", ".jpg", ".png", ".jpeg"):
        p = os.path.join(img_dir, name + ext) if not os.path.isabs(name) else name + ext
        if os.path.exists(p):
            return Image.open(p).convert("RGB")
    raise FileNotFoundError(f"screenshot {name} not in {img_dir}")


class Shot:
    def __init__(self, v, cap, img_dir, dur):
        self.base = D.window_base(cap)
        self.src = _load_img(img_dir, v["img"])
        self.dur = dur
        x0, y0, x1, y1 = D.WIN
        self.ww, self.wh = x1 - x0, y1 - y0
        sw, sh = self.src.size
        asp = self.ww / self.wh
        # initial view: the whole image, contained and centred (window-aspect rect in source px)
        if sw / sh > asp:
            w0 = sw
        else:
            w0 = sh * asp
        self.r0 = (sw / 2 - w0 / 2, sh / 2 - w0 / asp / 2, w0)
        f = v.get("focus")
        if f:
            fx0, fy0, fx1, fy1 = f
            fw, fh = fx1 - fx0, fy1 - fy0
            w1 = max(fw, fh * asp)
            cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
            ix0, iy0, iw = self.r0
            ih = iw / asp
            w1 = min(w1, iw)
            h1 = w1 / asp
            x = min(max(cx - w1 / 2, ix0), ix0 + iw - w1)
            y = min(max(cy - h1 / 2, iy0), iy0 + ih - h1)
            self.r1 = (x, y, w1)
        else:
            self.r1 = None
        self.mark = v.get("mark")
        self.t_zoom_end = T["zoom_start"] + T["zoom_dur"] if self.r1 else T["img_fade"]
        self._cache = {}

    def view(self, t):
        if not self.r1:
            return self.r0
        p = D.ease_sine((t - T["zoom_start"]) / T["zoom_dur"])
        x0, y0, w0 = self.r0
        x1, y1, w1 = self.r1
        w = w0 * (w1 / w0) ** p
        c0 = (x0 + w0 / 2, y0 + w0 / 2 / (self.ww / self.wh))
        c1 = (x1 + w1 / 2, y1 + w1 / 2 / (self.ww / self.wh))
        cx, cy = c0[0] + (c1[0] - c0[0]) * p, c0[1] + (c1[1] - c0[1]) * p
        return (cx - w / 2, cy - w / 2 / (self.ww / self.wh), w)

    def content(self, t):
        x, y, w = self.view(t)
        s = self.ww / w
        key = (round(x, 2), round(y, 2), round(w, 2))
        if key in self._cache:
            return self._cache[key].copy()
        if t <= T["zoom_start"] or t >= self.t_zoom_end:
            # high-quality still: crop then LANCZOS
            big = Image.new("RGB", (int(math.ceil(w)) + 2, int(math.ceil(w * self.wh / self.ww)) + 2), D.WHITE)
            big.paste(self.src, (int(round(-x)), int(round(-y))))
            im = big.resize((self.ww, self.wh), Image.LANCZOS, box=(x - round(x) + 0, y - round(y), x - round(x) + w,
                                                                    y - round(y) + w * self.wh / self.ww))
        else:
            im = self.src.transform((self.ww, self.wh), Image.AFFINE, (1 / s, 0, x, 0, 1 / s, y), Image.BICUBIC,
                                    fillcolor=D.WHITE)
        if len(self._cache) < 4:
            self._cache[key] = im.copy()
        return im

    def overlay(self, t):
        """Dim outside the mark + white ring + red frame, as RGBA over the window content."""
        if not self.mark:
            return None, 0
        a = (t - self.t_zoom_end) / T["dim_dur"]
        if a <= 0:
            return None, 0
        x, y, w = self.view(self.t_zoom_end + 1)
        s = self.ww / w
        mx0, my0, mx1, my1 = [(self.mark[0] - x) * s, (self.mark[1] - y) * s, (self.mark[2] - x) * s, (self.mark[3] - y) * s]
        if "_ov" not in self._cache:
            self._cache["_ov"] = _mark_overlay((self.ww, self.wh), (mx0, my0, mx1, my1))
        return self._cache["_ov"], min(1.0, a)

    def frame(self, t):
        im = self.content(t)
        ov, a = self.overlay(t)
        if ov is not None:
            im = im.convert("RGBA")
            D.paste_rgba(im, ov, (0, 0), a)
            im = im.convert("RGB")
        if t < T["img_fade"]:
            im = D.fade(im, D.WHITE, 1 - t / T["img_fade"])
        return D.put_in_window(self.base.copy(), im)

    def static_after(self):
        return max(self.t_zoom_end + (T["dim_dur"] if self.mark else 0), T["img_fade"])


def _mark_overlay(size, rect):
    m = D.MARK
    w, h = size
    x0, y0, x1, y1 = rect
    s = 2
    # dim with a rounded hole (the hole includes the white ring)
    hole = Image.new("L", (w * s, h * s), 0)
    pr = m["ring_out"]
    ImageDraw.Draw(hole).rounded_rectangle(((x0 - pr) * s, (y0 - pr) * s, (x1 + pr) * s, (y1 + pr) * s), m["r_ring"] * s, fill=255)
    hole = hole.resize((w, h), Image.LANCZOS)
    col, alpha = D.DIM
    dim = Image.new("RGBA", (w, h), col + (0,))
    dim.putalpha(Image.eval(hole, lambda v: int((255 - v) * alpha)))
    # white glow outside the ring
    glow = hole.filter(ImageFilter.GaussianBlur(m["glow"]))
    glow = ImageChops.multiply(Image.eval(glow, lambda v: int(v * m["glow_alpha"])), ImageChops.invert(hole))
    gl = Image.new("RGBA", (w, h), D.WHITE + (0,))
    gl.putalpha(glow)
    out = Image.alpha_composite(dim, gl)
    # white ring + red stroke
    ring = Image.new("L", (w * s, h * s), 0)
    d = ImageDraw.Draw(ring)
    d.rounded_rectangle(((x0 - pr) * s, (y0 - pr) * s, (x1 + pr) * s, (y1 + pr) * s), m["r_ring"] * s,
                        outline=255, width=(pr - m["red_out"]) * s)
    ring = ring.resize((w, h), Image.LANCZOS)
    wl = Image.new("RGBA", (w, h), D.WHITE + (0,))
    wl.putalpha(ring)
    out = Image.alpha_composite(out, wl)
    red = Image.new("L", (w * s, h * s), 0)
    ro, ri = m["red_out"], m["red_in"]
    ImageDraw.Draw(red).rounded_rectangle(((x0 - ro) * s, (y0 - ro) * s, (x1 + ro) * s, (y1 + ro) * s), m["r_red"] * s,
                                          outline=255, width=(ro - ri) * s)
    red = red.resize((w, h), Image.LANCZOS)
    rl = Image.new("RGBA", (w, h), D.RED + (0,))
    rl.putalpha(red)
    return Image.alpha_composite(out, rl)


class Route:
    """A ready screenshot of a guide page (PNG, any height), shown full width with a slow pan down."""
    def __init__(self, v, cap, img_dir, dur):
        self.base = D.window_base(cap)
        p = v.get("png") or v.get("img")
        src = _load_img(img_dir, p) if not os.path.exists(p) else Image.open(p).convert("RGB")
        x0, y0, x1, y1 = D.WIN
        self.ww, self.wh = x1 - x0, y1 - y0
        h = round(src.height * self.ww / src.width)
        self.page = src.resize((self.ww, h), Image.LANCZOS) if src.width != self.ww else src
        if self.page.height < self.wh:
            pg = Image.new("RGB", (self.ww, self.wh), D.WHITE)
            pg.paste(self.page, (0, 0))
            self.page = pg
        self.pan = min(self.page.height - self.wh, v.get("pan", 10 ** 6))
        self.t0, self.t1 = T["route_hold"], max(T["route_hold"] + 0.5, dur - T["route_end"])

    def frame(self, t):
        p = D.smoothstep((t - self.t0) / (self.t1 - self.t0))
        y = self.pan * p
        yi = int(y)
        im = self.page.crop((0, yi, self.ww, yi + self.wh + 1))
        if y != yi:
            im = im.transform((self.ww, self.wh), Image.AFFINE, (1, 0, 0, 0, 1, y - yi), Image.BILINEAR)
        else:
            im = im.crop((0, 0, self.ww, self.wh))
        if t < T["img_fade"]:
            im = D.fade(im, D.WHITE, 1 - t / T["img_fade"])
        return D.put_in_window(self.base.copy(), im)

    def static_after(self):
        return None if self.pan > 0 else T["img_fade"]


# ======================================================================= script -> scenes
def mp3_len(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def find_audio(aud, sid, i):
    if not aud:
        return None
    for n in (f"{sid}-{i}.mp3", f"{sid}-{i:02d}.mp3", f"{i}.mp3", f"s{i}.mp3", f"{sid}-{i}.wav", f"{i}.wav"):
        p = os.path.join(aud, n)
        if os.path.exists(p):
            return p
    return None


def plan(script, aud, silent=False, lead=None, tail=None):
    sid = script["id"]
    scenes = script["scenes"]
    out = []
    for i, sc in enumerate(scenes):
        kind = sc["visual"]["type"]
        a = find_audio(aud, sid, i)
        ld = T["lead_title"] if kind == "title" else T["lead"]
        tl = T["tail_title"] if kind == "title" else T["tail_end"] if kind == "end" else T["tail"]
        if lead is not None:
            ld = lead
        if tail is not None:
            tl = tail
        if "dur" in sc:
            dur = float(sc["dur"])
        elif a:
            dur = ld + mp3_len(a) + tl
        elif silent:
            dur = ld + max(2.0, len(sc.get("say", "").split()) / 2.6) + tl
        else:
            raise SystemExit(f"no narration for scene {i} ({sid}-{i}.mp3) in {aud}; use --silent or set dur")
        n = max(1, int(round(dur * FPS)))
        out.append(dict(i=i, kind=kind, frames=n, dur=n / FPS, audio=a, lead=ld))
    return out


def visual_for(sc, p, img_dir):
    v, cap, kind = sc["visual"], sc.get("cap", ""), sc["visual"]["type"]
    if kind == "title":
        im = D.title_card(v["big"], v.get("small", ""), v.get("logo", "cp-logo"))
        return Static(im, T["title_fade_in"], 0, p["dur"])
    if kind == "end":
        im = D.title_card(v["big"], v.get("small", ""), v.get("logo"))
        return Static(im, T["end_fade_in"], T["end_fade_out"], p["dur"])
    if kind == "card":
        return card_visual(v, cap)
    if kind == "compare":
        return compare_visual(v, cap)
    if kind == "modules":
        return modules_visual(v, cap)
    if kind == "shot":
        return Shot(v, cap, img_dir, p["dur"])
    if kind == "route":
        return Route(v, cap, img_dir, p["dur"])
    raise SystemExit(f"unknown visual type {kind}")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, **kw)
    if r.returncode:
        sys.stderr.write(r.stderr.decode(errors="replace")[-3000:])
        raise SystemExit(1)
    return r


def render(script, img_dir, aud, out, silent=False, lead=None, tail=None):
    P = plan(script, aud, silent, lead, tail)
    tmp = tempfile.mkdtemp(prefix="vid_")
    vtmp = os.path.join(tmp, "video.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", vtmp], stdin=subprocess.PIPE)
    poster = None
    for sc, p in zip(script["scenes"], P):
        vis = visual_for(sc, p, img_dir)
        sa = vis.static_after()
        last = None
        for k in range(p["frames"]):
            t = k / FPS
            if last is not None and sa is not None and t > sa + 1 / FPS:
                enc.stdin.write(last)
                continue
            im = vis.frame(t)
            last = im.tobytes()
            enc.stdin.write(last)
        if p["kind"] == "title" and poster is None:
            poster = vis.im
        print(f"scene {p['i']:2d} {p['kind']:8s} {p['dur']:6.2f}s", flush=True)
    enc.stdin.close()
    if enc.wait():
        raise SystemExit("ffmpeg (video) failed")
    # audio: each scene's narration delayed by its lead, padded/trimmed to the scene length
    wavs = []
    for p in P:
        w = os.path.join(tmp, f"a{p['i']}.wav")
        if p["audio"]:
            ms = int(round(p["lead"] * 1000))
            run(["ffmpeg", "-y", "-i", p["audio"], "-af", f"adelay={ms}:all=1,apad,atrim=duration={p['dur']:.4f},"
                 "aformat=sample_rates=48000:channel_layouts=mono", w])
        else:
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{p['dur']:.4f}", w])
        wavs.append(w)
    lst = os.path.join(tmp, "a.txt")
    open(lst, "w").write("\n".join(f"file '{w}'" for w in wavs))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "pcm_s16le", os.path.join(tmp, "audio.wav")])
    run(["ffmpeg", "-y", "-i", vtmp, "-i", os.path.join(tmp, "audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"])
    os.replace(out + ".tmp.mp4", out)
    if poster is not None:
        poster.save(os.path.splitext(out)[0] + "-poster.jpg", quality=90)
    shutil.rmtree(tmp, ignore_errors=True)
    print("done", out, round(sum(p["dur"] for p in P), 2), "s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--img", default=os.path.join(D.GUIDE, "img"))
    ap.add_argument("--aud")
    ap.add_argument("--out", required=True)
    ap.add_argument("--silent", action="store_true", help="no narration: silent audio, scene length from dur/say")
    ap.add_argument("--still", type=int, help="render one frame of this scene index to --out (png)")
    ap.add_argument("--at", type=float, help="time inside the scene for --still (default: when it is settled)")
    ap.add_argument("--lead", type=float, help="override narration lead for every scene")
    ap.add_argument("--tail", type=float, help="override narration tail for every scene")
    a = ap.parse_args()
    script = json.load(open(a.script, encoding="utf-8"))
    if a.still is not None:
        P = plan(script, a.aud, True, a.lead, a.tail)
        sc, p = script["scenes"][a.still], P[a.still]
        vis = visual_for(sc, p, a.img)
        t = a.at if a.at is not None else min(p["dur"] - 0.05, (vis.static_after() or p["dur"] / 2) + 0.1)
        vis.frame(t).save(a.out)
        print("still", a.still, p["kind"], "t=%.2f" % t, a.out)
        return
    render(script, a.img, a.aud, a.out, a.silent, a.lead, a.tail)


if __name__ == "__main__":
    main()
