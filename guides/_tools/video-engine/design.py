# -*- coding: utf-8 -*-
"""Look of the guide videos (v2), rebuilt from the finished m365-copilot-map videos (Dec 2026).

Every number here was measured on frames of vid/m03.mp4, overview.mp4 and the other module videos at 1920x1080
(see README.md, "How the look was measured"). Drawing is plain Pillow (raqm/fribidi/harfbuzz for Hebrew), no browser.

Main API (used by render.py and how-video/cards.py):
  W, H, FPS, WIN, WR                    frame size, the rounded screenshot window (x0, y0, x1, y1) and its radius
  scene_bg()                            the light pastel background of every middle scene (RGB, cached)
  title_bg()                            the blue -> violet -> pink background of title/end cards (RGB, cached)
  caption(img, text)                    the white caption pill with the green dot, under the content area
  window_base(cap)                      scene background + window shadow + white window + caption (RGB)
  title_card(big, small, logo)          full title/end card (RGB). logo: None, a fig/ name ("cp-logo") or a path
  font(weight, size), text_size(), draw_text(), draw_rich(), wrap_rich()   Hebrew text helpers (RTL)
  rounded(), shadow(), pill(), emoji_img(), icon_img()                    primitives
"""
import io
import os, re, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
GUIDE = os.path.join(REPO, "guides", "m365-copilot-map")
FIG = os.path.join(GUIDE, "fig")
FONT_DIR = os.path.join(HERE, "fonts")
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

W, H, FPS = 1920, 1080, 30
SS = 2  # supersampling for shapes with curved edges

# ---------------------------------------------------------------- colours (measured)
NAVY = (31, 25, 69)          # caption, labels, group headers (#1f1945)
INK = (31, 28, 31)           # regular body text on white
WHITE = (255, 255, 255)
GREEN = (133, 190, 60)       # caption dot, title-card dot, compare check circles
BLUE = (37, 99, 235)         # accent 1  (#2563eb)
VIOLET = (124, 58, 237)      # accent 2  (#7c3aed)
PINK = (219, 39, 119)        # accent 3  (#db2777)
ORANGE = (249, 115, 22)      # accent 4  (#f97316)
ACCENTS = [BLUE, VIOLET, PINK, ORANGE]
RED = (214, 38, 32)          # mark frame on screenshots
SHADOW = (60, 40, 140)       # colour of every soft shadow
DIM = ((40, 24, 143), 0.20)
CARD_BORDER = (188, 180, 228)  # overlay outside the mark

# ---------------------------------------------------------------- layout (measured, px at 1920x1080)
WIN = (110, 44, 1810, 894)   # screenshot / filmed-page window; 1700 x 850
WR = 28                      # window corner radius
CONTENT_CY = 465             # vertical centre of cards / compare / modules (content area 0..930)
CAP = dict(y0=960, h=84, size=43, weight=600, pad=47, dot=19, gap=24)

TITLE = dict(badge=(250, 155), badge_r=28, carmel_w=186, gap_badge_tile=40, tile=184, tile_r=46, ring=10,
             ring_alpha=0.17, tile_logo=132, gap_logo_text=37, big_size=112, big_weight=700, line=125,
             big_maxw=1600,  # one line up to ~1600 px, else balanced lines (CSS text-wrap: balance)
             gap_text_pill=44, pill_h=87, pill_size=44.6, pill_weight=600, pill_pad=44,
             pill_fill=0.15, pill_border=0.55, pill_dot=16, pill_gap=23)

CARD = dict(w=1080, w_max=1600,  # width grows with the longest line (min 1080), then wraps
            row_h=146, gap=26, r=27, edge=10, tile=96, tile_r=24, tile_inset=34, text_gap=33,
            size=54, size_few=57.5,  # text is ~6.5% larger when the card has 3 rows or fewer (measured)
            label_weight=700, weight=400, line=70, emoji=60, icon=60, pad_l=66,
            sh_blur=34, sh_opacity=0.15,  # card shadow (dy 10)
            kicker_h=66, kicker_size=39, kicker_weight=700, kicker_pad=37, kicker_gap=32)

COMPARE = dict(w=810, gap=60, head_h=136, r=40, head_size=59, head_weight=700, head_pad=50,
               size=57.5, weight=400, line=74, item_gap=35, check=44, check_pad=48, text_gap=30,
               item_w=436,  # item lines wrap at ~7.5 em in the originals (m03: 'לכל שאלה / שקשורה לעבודה')
               body_top=46, body_bottom=50, icon_tile=84, icon_gap=24)

# ---------------------------------------------------------------- timing (measured)
TIMING = dict(
    title_fade_in=0.5, end_fade_in=0.3, end_fade_out=0.8,  # m03: end fades to black over its last 0.8 s
    lead_title=0.40, lead=0.15,                # narration delay inside its scene
    tail_title=0.35, tail=0.25, tail_end=0.80,  # silence after the narration file ends
    img_fade=0.4,                              # screenshot fades in from white at scene start
    zoom_start=0.6, zoom_dur=4.0,              # shot: hold on the whole image, then eased zoom to focus
    dim_dur=0.45,                              # dim + red frame fade in when the zoom ends
    reveal_start=0.17, reveal_dur=0.5, reveal_dy=30,  # card/compare items: fade + slide up
    card_stagger=0.42, compare_stagger=0.5, modules_stagger=0.33,
    route_hold=0.8, route_end=0.8,             # route: smoothstep pan starts after hold, ends this long before the cut
)


# Vertical nudge for "rm"/"mm" anchored text, as a fraction of the font size (Rubik's middle sits a bit high)
TEXT_DY = -0.055
CHECK_DY = -7       # compare: check circle centre relative to the first text line's middle

# Modules map (overview.mp4 142-153 s): three columns of white group boxes
MODULES = dict(
    span=(50, 1870), pad=40, r=36,
    head_size=45, head_weight=700, head_y=58,   # group header, middle line y from the box top
    bar=(120, 6), bar_y=95,                     # gradient underline
    head_block=155,                             # box top -> first item's centre
    pitch=86, tail=65, vgap=31,                 # item pitch, last item centre -> box bottom, gap between boxes
    num=64, num_size=32,                        # gradient number circle and its digit
    size=36, weight=500, gap=24,                # item text and its gap from the circle
    icon=44,                                    # app logo inside a 64px white tile (Office group)
)

# Mark on a shot: padding around the mark rect in screen px (after the zoom)
MARK = dict(
    red_in=10, red_out=16,      # red stroke from 10 to 16 px outside the mark
    ring_out=21,                # white ring from 16 to 21 px; the dim hole includes it
    r_red=16, r_ring=21,        # corner radii
    glow=8, glow_alpha=0.8,     # soft white glow outside the ring
)


def ease_sine(p):
    p = min(1.0, max(0.0, p))
    return 0.5 - 0.5 * np.cos(np.pi * p)


def smoothstep(p):
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def ease_out_sine(p):
    p = min(1.0, max(0.0, p))
    return float(np.sin(p * np.pi / 2))


# ---------------------------------------------------------------- fonts
def _build_fonts():
    """Rubik TTFs (Hebrew + Latin merged) from the guide's woff2 files; needs fontTools + brotli."""
    from fontTools.ttLib import TTFont
    from fontTools.merge import Merger
    os.makedirs(FONT_DIR, exist_ok=True)
    src = os.path.join(GUIDE, "fonts")
    for w in (400, 500, 600, 700):
        out = os.path.join(FONT_DIR, f"Rubik-{w}.ttf")
        if os.path.exists(out):
            continue
        paths = []
        for sub in ("hebrew", "latin"):
            f = TTFont(os.path.join(src, f"rubik-{sub}-{w}-normal.woff2"))
            f.flavor = None
            p = f"/tmp/rubik-{sub}-{w}.ttf"
            f.save(p)
            paths.append(p)
        Merger().merge(paths).save(out)


@functools.lru_cache(None)
def font(weight, size):
    path = os.path.join(FONT_DIR, f"Rubik-{weight}.ttf")
    if not os.path.exists(path):
        _build_fonts()
    return ImageFont.truetype(path, float(size), layout_engine=ImageFont.Layout.RAQM)


def text_size(text, weight, size):
    """Advance width and ink bbox of one RTL run."""
    f = font(weight, size)
    return f.getlength(text, direction="rtl"), f.getbbox(text, direction="rtl")


def draw_text(img, xy, text, weight, size, fill, anchor="ra"):
    """Draws one RTL run. anchor as in Pillow ('ra' = right/ascender, 'mm' = centre)."""
    d = ImageDraw.Draw(img)
    if anchor[1] == "m":  # vertical middle: Rubik's metric middle sits a little low, nudge it (measured)
        xy = (xy[0], xy[1] + TEXT_DY * size)
    d.text(xy, text, font=font(weight, size), fill=fill, anchor=anchor, direction="rtl")


def parse_rich(s, weight, bold):
    """'**label:** rest' -> [(text, weight), ...]"""
    out = []
    for i, part in enumerate(re.split(r"\*\*", s)):
        if part:
            out.append((part, bold if i % 2 else weight))
    return out


def _runs_width(runs, size):
    return sum(font(w, size).getlength(t, direction="rtl") for t, w in runs)


def wrap_rich(runs, size, maxw):
    """Word-wraps styled runs into lines (each a list of runs)."""
    words = []  # (word, weight, space_before)
    for t, w in runs:
        for i, tok in enumerate(re.split(r"(\s+)", t)):
            if not tok:
                continue
            if tok.isspace():
                words.append((" ", w))
            else:
                words.append((tok, w))
    lines, cur = [], []
    for tok, w in words:
        trial = cur + [(tok, w)]
        if tok != " " and cur and _runs_width(_merge(trial), size) > maxw:
            while cur and cur[-1][0] == " ":
                cur.pop()
            lines.append(_merge(cur))
            cur = [(tok, w)]
        else:
            if tok == " " and not cur:
                continue
            cur = trial
    while cur and cur[-1][0] == " ":
        cur.pop()
    if cur:
        lines.append(_merge(cur))
    return lines


def wrap_balanced(runs, size, maxw):
    """Like wrap_rich, but with the same number of lines made as even as possible (CSS text-wrap: balance)."""
    lines = wrap_rich(runs, size, maxw)
    n = len(lines)
    if n < 2:
        return lines
    lo, hi = maxw / n, maxw
    for _ in range(20):
        mid = (lo + hi) / 2
        if len(wrap_rich(runs, size, mid)) <= n:
            hi = mid
        else:
            lo = mid
    return wrap_rich(runs, size, hi)


def _merge(toks):
    out = []
    for t, w in toks:
        if out and out[-1][1] == w:
            out[-1] = (out[-1][0] + t, w)
        else:
            out.append((t, w))
    return out


def draw_rich(img, x_right, y, runs, size, fill, bold_fill=None):
    """Draws styled runs of one line right-to-left; y = top of the em box (Pillow 'ra' anchor)."""
    d = ImageDraw.Draw(img)
    x = x_right
    for t, w in runs:
        f = font(w, size)
        adv = f.getlength(t, direction="rtl")
        col = bold_fill if (bold_fill and w >= 600) else fill
        d.text((x, y), t, font=f, fill=col, anchor="ra", direction="rtl")
        x -= adv
    return x_right - x


# ---------------------------------------------------------------- backgrounds (fitted to the real frames)
# scene background: base + four corner glows, linear fall-off in a farthest-corner ellipse
_SB_BASE = (251.4, 248.0, 247.7)
_SB_CORNERS = [((0, 0), 0.40, (-38.6, -29.2, 4.7)), ((W, 0), 0.36, (-22.5, -34.3, -4.0)),
               ((0, H), 0.30, (-3.0, -22.5, -34.0)), ((W, H), 0.44, (-1.4, -23.6, -27.4))]
# title background: 120deg linear gradient (11 fitted stops) + two soft glows
_TB_ANGLE = 120
_TB_STOPS = [(36, 97, 235), (53, 89, 235), (69, 80, 235), (86, 73, 236), (102, 65, 236), (119, 56, 237),
             (140, 54, 215), (158, 49, 191), (176, 42, 168), (204, 48, 131), (233, 71, 73)]
_TB_GLOWS = [((1700, 100), 600, (15, 31, 10)), ((0, 1080), 500, (14, 15, 1))]


def _grid():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return x + 0.5, y + 0.5


def _dither(a):
    rng = np.random.default_rng(7)
    return np.clip(a + rng.uniform(-0.5, 0.5, a.shape), 0, 255).astype(np.uint8)


@functools.lru_cache(None)
def _scene_bg_arr():
    x, y = _grid()
    out = np.zeros((H, W, 3), np.float32) + np.array(_SB_BASE, np.float32)
    for (cx, cy), R, d in _SB_CORNERS:
        r = np.sqrt(((x - cx) / W) ** 2 + ((y - cy) / H) ** 2) / np.sqrt(2)
        out += np.clip(1 - r / R, 0, 1)[..., None] * np.array(d, np.float32)
    return _dither(out)


def scene_bg():
    return Image.fromarray(_scene_bg_arr())


@functools.lru_cache(None)
def _title_bg_arr():
    x, y = _grid()
    a = np.deg2rad(_TB_ANGLE)
    dx, dy = np.sin(a), -np.cos(a)
    L = abs(W * np.sin(a)) + abs(H * np.cos(a))
    t = np.clip(((x - W / 2) * dx + (y - H / 2) * dy) / L + 0.5, 0, 1) * (len(_TB_STOPS) - 1)
    i = np.minimum(t.astype(int), len(_TB_STOPS) - 2)
    f = (t - i)[..., None]
    st = np.array(_TB_STOPS, np.float32)
    out = st[i] * (1 - f) + st[i + 1] * f
    for (gx, gy), R, d in _TB_GLOWS:
        out += np.clip(1 - np.hypot(x - gx, y - gy) / R, 0, 1)[..., None] * np.array(d, np.float32)
    return _dither(out)


def title_bg():
    return Image.fromarray(_title_bg_arr())


# ---------------------------------------------------------------- primitives
def rounded_mask(size, r, ss=SS):
    w, h = size
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def paste_rgba(dst, src, xy, alpha=1.0):
    """Alpha-composites an RGBA image onto dst (RGB or RGBA) at integer xy, with extra opacity."""
    if alpha <= 0:
        return
    if alpha < 1:
        a = src.getchannel("A").point(lambda v: int(v * alpha + 0.5))
        src = src.copy()
        src.putalpha(a)
    x, y = int(round(xy[0])), int(round(xy[1]))
    if dst.mode == "RGBA":
        # proper "over" compositing (Image.paste with a mask would square the alpha on a transparent layer)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(dst.width, x + src.width), min(dst.height, y + src.height)
        if x1 <= x0 or y1 <= y0:
            return
        part = src.crop((x0 - x, y0 - y, x1 - x, y1 - y))
        if part.mode != "RGBA":
            part = part.convert("RGBA")
        dst.alpha_composite(part, (x0, y0))
    else:
        dst.paste(src, (x, y), src)


def shadow(size, r, blur=24, opacity=0.16, color=SHADOW, spread=0):
    """Soft shadow as RGBA, with a margin of 3*blur around the box (returns image and margin)."""
    w, h = size
    m = int(blur * 3) + abs(spread)
    a = Image.new("L", (w + 2 * m, h + 2 * m), 0)
    ImageDraw.Draw(a).rounded_rectangle((m - spread, m - spread, m + w + spread, m + h + spread), r + spread,
                                        fill=int(255 * opacity))
    a = a.filter(ImageFilter.GaussianBlur(blur / 2))
    im = Image.new("RGBA", a.size, color + (0,))
    im.putalpha(a)
    return im, m


def box(img, rect, r, fill=WHITE, sh=None, alpha=1.0):
    """White (or any) rounded box with an optional shadow (dict: dy, blur, opacity), onto RGBA layer img."""
    x0, y0, x1, y1 = [int(round(v)) for v in rect]
    w, h = x1 - x0, y1 - y0
    if sh:
        s, m = shadow((w, h), r, sh.get("blur", 24), sh.get("opacity", 0.16), sh.get("color", SHADOW))
        paste_rgba(img, s, (x0 - m, y0 - m + sh.get("dy", 10)), alpha)
    layer = Image.new("RGBA", (w, h), fill + (255,) if len(fill) == 3 else fill)
    layer.putalpha(ImageChops.multiply(rounded_mask((w, h), r), layer.getchannel("A")))
    paste_rgba(img, layer, (x0, y0), alpha)


def hgrad(size, c0, c1):
    """Horizontal gradient, c0 at the left edge, c1 at the right."""
    w, h = size
    t = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    a = np.array(c0, np.float32) * (1 - t) + np.array(c1, np.float32) * t
    return Image.fromarray(np.repeat(a, h, 0).astype(np.uint8))


EMOJI_DIR = os.path.join(HERE, "emoji")  # Fluent "Flat" SVGs, named by code points (see fetch_emoji.py)


def emoji_key(ch):
    return "-".join(f"{ord(c):x}" for c in ch if ord(c) != 0xFE0F)


@functools.lru_cache(None)
def emoji_img(ch, size):
    """An emoji as a size x size RGBA image, glyph scaled to fill size.
    The original videos show Microsoft's Fluent (Windows) flat emoji; those are used when emoji/<codepoints>.svg
    exists (fetch_emoji.py downloads them). Otherwise Noto Color Emoji is the fallback (different drawings)."""
    svg = os.path.join(EMOJI_DIR, emoji_key(ch) + ".svg")
    if os.path.exists(svg):
        import cairosvg
        # whole 32x32 em box, like a browser draws the glyph at font-size = size (no crop: keeps relative sizes)
        im = Image.open(io.BytesIO(cairosvg.svg2png(url=svg, output_width=size * 4, output_height=size * 4)))
        return im.convert("RGBA").resize((size, size), Image.LANCZOS)
    else:
        f = ImageFont.truetype(EMOJI_FONT, 109, layout_engine=ImageFont.Layout.RAQM)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
    bb = im.getbbox()
    if not bb:
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    im = im.crop(bb)
    s = size / max(im.size)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
    return out


@functools.lru_cache(None)
def icon_img(name, size):
    """A logo from fig/ (e.g. 'cp-logo', 'of-excel', 'carmel-logo') or a path; size = width."""
    path = name if os.path.sep in name else None
    if not path:
        for ext in (".png", ".svg", ".jpg"):
            p = os.path.join(FIG, name + ext)
            if os.path.exists(p):
                path = p
                break
    if path is None:
        raise FileNotFoundError(name)
    if path.endswith(".svg"):
        import cairosvg, io
        png = cairosvg.svg2png(url=path, output_width=size * 3)
        im = Image.open(io.BytesIO(png)).convert("RGBA")
    else:
        im = Image.open(path).convert("RGBA")
    h = round(im.height * size / im.width)
    return im.resize((size, h), Image.LANCZOS)


def is_emoji(tok):
    return bool(tok) and any(ord(c) > 0x2100 and not (0x0590 <= ord(c) <= 0x05FF) for c in tok)


# ---------------------------------------------------------------- caption pill (bottom)
@functools.lru_cache(64)
def _caption_layer(text):
    c = CAP
    tw, _ = text_size(text, c["weight"], c["size"])
    w = int(round(c["pad"] + tw + c["gap"] + c["dot"] + c["pad"]))
    x0 = (W - w) // 2
    y0, h = c["y0"], c["h"]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    box(lay, (x0, y0, x0 + w, y0 + h), h // 2, WHITE, sh=dict(dy=10, blur=26, opacity=0.18))
    # text right after the dot (RTL: dot on the right)
    x_dot1 = x0 + w - c["pad"]
    d = ImageDraw.Draw(lay)
    cy = y0 + h / 2
    _dot(lay, (x_dot1 - c["dot"] / 2, cy), c["dot"], GREEN)
    draw_text(lay, (x_dot1 - c["dot"] - c["gap"], cy), text, c["weight"], c["size"], NAVY, anchor="rm")
    return lay


def _dot(img, centre, dia, col):
    s = 4
    m = Image.new("L", (int(dia * s) + 4, int(dia * s) + 4), 0)
    ImageDraw.Draw(m).ellipse((2, 2, 2 + dia * s, 2 + dia * s), fill=255)
    m = m.resize((m.width // s, m.height // s), Image.LANCZOS)
    lay = Image.new("RGBA", m.size, col + (255,))
    lay.putalpha(m)
    paste_rgba(img, lay, (centre[0] - m.width / 2, centre[1] - m.height / 2))


def caption(img, text):
    if text:
        paste_rgba(img, _caption_layer(text), (0, 0))
    return img


# ---------------------------------------------------------------- window (screenshots, filmed pages)
@functools.lru_cache(None)
def _window_shadow():
    x0, y0, x1, y1 = WIN
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0 + 10, y0 + 24, x1 - 10, y1 + 20), WR, fill=80)
    sh = sh.filter(ImageFilter.GaussianBlur(28))
    lay = Image.new("RGBA", (W, H), SHADOW + (0,))
    lay.putalpha(sh)
    return lay


@functools.lru_cache(None)
def window_mask():
    x0, y0, x1, y1 = WIN
    return rounded_mask((x1 - x0, y1 - y0), WR, ss=3)


@functools.lru_cache(None)
def window_edge():
    """1 px white hairline just outside the window (measured on m03 frames; edge.png of the how-video)."""
    x0, y0, x1, y1 = WIN
    s = 4
    m = Image.new("L", (W * s, H * s), 0)
    ImageDraw.Draw(m).rounded_rectangle(((x0 - 1) * s, (y0 - 1) * s, (x1 + 1) * s - 1, (y1 + 1) * s - 1), (WR + 1) * s,
                                        outline=255, width=s)
    m = m.resize((W, H), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), WHITE + (0,))
    lay.putalpha(m)
    return lay


@functools.lru_cache(64)
def _window_base(cap):
    im = scene_bg().convert("RGBA")
    paste_rgba(im, _window_shadow(), (0, 0))
    x0, y0, x1, y1 = WIN
    white = Image.new("RGBA", (x1 - x0, y1 - y0), WHITE + (255,))
    white.putalpha(window_mask())
    paste_rgba(im, white, (x0, y0))
    paste_rgba(im, window_edge(), (0, 0))
    caption(im, cap)
    return im.convert("RGB")


def window_base(cap):
    return _window_base(cap).copy()


def put_in_window(base, content):
    """content: RGB 1700x850 picture of the window's inside; pasted with the rounded mask."""
    x0, y0, _, _ = WIN
    base.paste(content, (x0, y0), window_mask())
    return base


# ---------------------------------------------------------------- title / end cards
def _pill_title(img, cy, text):
    t = TITLE
    tw, _ = text_size(text, t["pill_weight"], t["pill_size"])
    w = int(round(t["pill_pad"] * 2 + tw + t["pill_gap"] + t["pill_dot"]))
    h = t["pill_h"]
    x0 = (W - w) // 2
    y0 = int(round(cy - h / 2))
    m = rounded_mask((w, h), h // 2, ss=3)
    fill = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    fill.putalpha(m.point(lambda v: int(v * t["pill_fill"])))
    paste_rgba(img, fill, (x0, y0))
    # 2 px border
    s = 3
    bm = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(bm).rounded_rectangle((0, 0, w * s - 1, h * s - 1), h * s // 2, outline=255, width=2 * s)
    bm = bm.resize((w, h), Image.LANCZOS).point(lambda v: int(v * t["pill_border"]))
    border = Image.new("RGBA", (w, h), WHITE + (0,))
    border.putalpha(bm)
    paste_rgba(img, border, (x0, y0))
    xr = x0 + w - t["pill_pad"]
    _dot(img, (xr - t["pill_dot"] / 2, cy), t["pill_dot"], GREEN)
    draw_text(img, (xr - t["pill_dot"] - t["pill_gap"], cy), text, t["pill_weight"], t["pill_size"], WHITE, anchor="rm")


def title_card(big, small, logo=None):
    """Title card (with an app logo tile) or end card (logo=None). Returns RGB 1920x1080."""
    t = TITLE
    img = title_bg().convert("RGBA")
    lines = wrap_balanced([(big, t["big_weight"])], t["big_size"], t["big_maxw"])
    bw, bh = t["badge"]
    total = bh + (t["gap_badge_tile"] + t["tile"] if logo else 0) + t["gap_logo_text"] + \
        t["line"] * len(lines) + t["gap_text_pill"] + t["pill_h"]
    y = round(H / 2 - total / 2)
    # Carmel badge
    bx = (W - bw) // 2
    box(img, (bx, y, bx + bw, y + bh), t["badge_r"], WHITE, sh=dict(dy=14, blur=34, opacity=0.30, color=(30, 10, 90)))
    cl = icon_img("carmel-logo", t["carmel_w"])
    paste_rgba(img, cl, ((W - cl.width) / 2, y + (bh - cl.height) / 2))
    y += bh
    if logo:
        y += t["gap_badge_tile"]
        s, rr = t["tile"], t["ring"]
        tx = (W - s) // 2
        ring = Image.new("RGBA", (s + 2 * rr, s + 2 * rr), WHITE + (0,))
        ring.putalpha(rounded_mask(ring.size, t["tile_r"] + rr).point(lambda v: int(v * t["ring_alpha"])))
        paste_rgba(img, ring, (tx - rr, y - rr))
        box(img, (tx, y, tx + s, y + s), t["tile_r"], (249, 247, 254), sh=dict(dy=14, blur=30, opacity=0.25, color=(30, 10, 90)))
        lg = icon_img(logo, t["tile_logo"])
        paste_rgba(img, lg, ((W - lg.width) / 2, y + (s - lg.height) / 2))
        y += s
    y += t["gap_logo_text"]
    for ln in lines:
        txt = ln[0][0]
        # soft text shadow
        sh = Image.new("RGBA", (W, t["line"] + 60), (0, 0, 0, 0))
        draw_text(sh, (W / 2, 30), txt, t["big_weight"], t["big_size"], (30, 10, 80, 70), anchor="ma")
        sh = sh.filter(ImageFilter.GaussianBlur(9))
        paste_rgba(img, sh, (0, y - 30 + 6))
        draw_text(img, (W / 2, y), txt, t["big_weight"], t["big_size"], WHITE, anchor="ma")
        y += t["line"]
    y += t["gap_text_pill"]
    _pill_title(img, y + t["pill_h"] / 2, small)
    return img.convert("RGB")


def fade(img, color, alpha):
    """Blend RGB img towards a flat colour (alpha 0 = img, 1 = colour)."""
    if alpha <= 0:
        return img
    return Image.blend(img, Image.new("RGB", img.size, color), min(1.0, alpha))


def rich_width(runs, size):
    """Width of styled runs on one line."""
    return _runs_width(runs, size)
