"""Daily Microsoft-news video, in the style of "חידושי מייקרוסופט 20.11" (square 1080, music + captions, no narration).
Usage: python3 video_engine.py spec.json [--still SECONDS]
spec.json (all text Hebrew, HTML allowed: <b> = yellow, <em> = green, <bdi> for English inside Hebrew):
{
  "out": "video.mp4",
  "states_dir": "states",                      # PNGs made with apps.render_states
  "hook": [[["big","..."],["mid","..."]], [["mid","..."],["big","..."]]],   # 2 opening text scenes, 2 lines each
  "intro": {"kicker": "החידוש של השבוע ב-Copilot", "name": "Accounting skills", "sub": "..."},
  "demo": [{"state": "s0", "cap": "pill html", "cam": [cx, cy, zoom], "beats": 8}, ...],   # 4-7 steps
  "example": {"q": "ומה זה אומר<br><em>לאנשי כספים?</em>", "cards": [["📥","title","line"], x3]},
  "warn": {"cards": [["⚠️","title","line"], 1-3 cards], "tip": "נסו קודם על <b>קובץ תרגול</b>"},
  "takeaway": ["mid html line 1", "mid html line 2"],
  "music": {"style": "nu_disco", "seed": 123},  # optional – default: style rotates by date, details drawn from the date (see music.py)
  "program": "Copilot",                          # colors, icon and course from brand.json "programs"
  "series_no": 23, "date": "05.12.2026",         # "חידוש יומי #23" (optional)
  "voice": {"h0": "voice/h0.mp3", ...},          # optional narration, one file per scene (see NARRATION.md)
  "captions": {"h0": [["מילה", 0.08, 0.42], ...]},  # optional word timings per voice line (seconds from the start of the line, from speech-to-text)
  "course": {"name": "...", "url": "https://..."}, # optional – overrides the program's course on the end card
  "thumb_state": "s2"                            # optional – screen for the YouTube thumbnail (default: middle demo step)
}
demo step "point": [x, y] (0..1 of the screen) = where the cursor goes, clicks and the spotlight shines (default: the cam centre when zoomed in).
Outputs: video.mp4 (square), video_vertical.mp4 (9:16), thumb.png (1280x720), chapters.json, captions.srt (YouTube CC track).
Captions are burned into the picture only when brand "burned_captions" is true (Carmel: false since 14.12.2026).
cam: cx, cy = 0..1 point of the screen to center on, zoom 1.0 = whole screen (1.3-1.7 = zoom in).
"""
import json, math, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageChops

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from apps import FONT_FACE
import music as MUSIC

args = sys.argv[1:]
STILL = None
if "--still" in args:
    i = args.index("--still"); STILL = float(args[i + 1]); del args[i:i + 2]
SPEC_PATH = Path(args[0]).resolve(); SPEC = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
BASE = SPEC_PATH.parent
MP = MUSIC.pick(SPEC.get("music"))   # style + tempo of today's music (changes every day)
FPS = 30; BPM = MP["bpm"]; B = 60 / BPM; W = H = 1080
import os
BRAND_DIR = Path(os.environ.get("BRAND_DIR") or (HERE.parent / "profiles" / "carmel" / "brand")).resolve()   # the profile's brand folder
BRAND = json.loads((BRAND_DIR / "brand.json").read_text(encoding="utf-8")); C = dict(BRAND["colors"])
PROG = SPEC.get("program", ""); PT = BRAND.get("programs", {}).get(PROG, {})
if BRAND.get("program_colors", True): C.update(PT.get("colors", {}))   # per-program colours (off for Carmel: always the brand colours)
ICON = PT.get("icon", "💡")
LIGHT = BRAND.get("theme") == "light"; LT = BRAND.get("light", {})   # Carmel 14.12: light background, navy text, colour logo (Tzafnat 14.12 items 1, 2, 11)
LOGO_FILE = BRAND.get("logo_top", BRAND.get("logo_png", BRAND["logo"])) if LIGHT else BRAND.get("logo_on_dark", BRAND["logo"])
BURN = BRAND.get("burned_captions", True)   # Carmel: false – no captions inside the picture; a captions.srt file goes to YouTube (CC, off by default)
def _character():
    """The character rotates by date through brand "characters" (Tzafnat 14.12 item 12)."""
    chars = BRAND.get("characters")
    if chars == []: return None   # a profile without a character (Guy, 20.12.2026)
    chars = chars or [BRAND.get("character", "character.png")]
    m = re.match(r"(\d+)\.(\d+)\.(\d+)", SPEC.get("date", ""))
    k = (int(m.group(1)) + 31 * int(m.group(2))) if m else 0
    return BRAND_DIR / chars[k % len(chars)]
COURSE = SPEC.get("course") or ({"name": PT["course"], "url": PT["url"]} if PT.get("url") else None)
SLABEL = SPEC.get("series_label", "חידוש יומי")   # changes with the day's content type
TAG = BRAND.get("series_tag", True)   # Carmel: false – no "טיפ יומי #N · <program>" tag anywhere in the video (Tzafnat 06.12/08.12, Guy 12.12.2026)
SERIES = f'{SLABEL} #{SPEC["series_no"]}' if SPEC.get("series_no") else SLABEL
STATES = (BASE / SPEC.get("states_dir", "states"))
WORK = BASE / "work"; SPR_DIR = WORK / "sprites"; HTML_DIR = WORK / "html"
SPR_DIR.mkdir(parents=True, exist_ok=True); HTML_DIR.mkdir(parents=True, exist_ok=True)


def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


CSS = f"""{FONT_FACE}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{background:transparent;width:1800px;height:1100px;overflow:hidden}}
body{{font-family:'Heebo',Arial,sans-serif;direction:rtl;display:flex;align-items:center;justify-content:center}}
.big{{font-size:140px;font-weight:900;color:#fff;line-height:1.08;text-align:center;text-shadow:0 8px 30px rgba(0,0,0,.45)}}
.mid{{font-size:96px;font-weight:900;color:#fff;line-height:1.15;text-align:center;text-shadow:0 6px 24px rgba(0,0,0,.45)}}
.big em,.mid em,.pill em,.sub em{{font-style:normal;color:{C['accent']}}}
.big b,.mid b,.pill b,.sub b{{color:{C['highlight']}}}
.pill{{font-size:62px;font-weight:800;color:#fff;background:{C['pill_bg']};border-radius:26px;padding:20px 42px;border-right:16px solid {C['accent']};box-shadow:0 14px 40px rgba(0,0,0,.35);white-space:nowrap}}
.card{{width:1000px;background:#fff;border-radius:36px;padding:38px 50px;display:flex;gap:36px;align-items:center;box-shadow:0 20px 60px rgba(0,0,0,.4)}}
.card .ic{{font-size:110px;line-height:1}}
.card h3{{font-size:66px;font-weight:900;color:{C['card_title']};line-height:1.1}}
.card p{{font-size:42px;font-weight:500;color:{C['card_text']};margin-top:10px;line-height:1.3}}
.card.sm{{padding:28px 44px}} .card.sm h3{{font-size:58px}} .card.sm .ic{{font-size:90px}} .card.sm p{{font-size:40px}}
.sub{{font-size:60px;font-weight:700;color:#E8F5E0;text-align:center;line-height:1.3}}
.contact{{font-size:48px;font-weight:700;color:#fff;text-align:center;line-height:1.5}}
.contact div{{direction:ltr;unicode-bidi:isolate}}
.plate{{padding:10px;filter:drop-shadow(0 0 5px rgba(255,255,255,.75)) drop-shadow(0 0 16px rgba(255,255,255,.35)) drop-shadow(0 10px 26px rgba(0,0,0,.3))}}
.plate img{{width:520px;display:block}}
bdi{{unicode-bidi:isolate;direction:ltr}}
.tile{{width:210px;height:210px;border-radius:52px;background:linear-gradient(145deg,{C['accent']},{C['bg_mid']});display:flex;align-items:center;justify-content:center;font-size:130px;box-shadow:0 16px 44px rgba(0,0,0,.4);border:6px solid rgba(255,255,255,.55)}}
.series{{font-size:54px;font-weight:800;color:{C['bg_dark']};background:{C['accent']};border-radius:60px;padding:14px 44px;white-space:nowrap;box-shadow:0 12px 34px rgba(0,0,0,.35)}}
.cap{{font-size:52px;font-weight:800;color:#fff;background:rgba(8,12,34,.84);border-radius:24px;padding:12px 36px;white-space:nowrap;line-height:1.25}}
.cap .on{{color:{C['highlight']};text-decoration:underline;text-decoration-thickness:6px;text-underline-offset:10px}}
.step{{font-size:38px;font-weight:800;color:#fff;background:{C['bg_dark']};border:4px solid {C['accent']};border-radius:40px;padding:6px 26px;white-space:nowrap}}
.course{{font-size:58px;font-weight:800;color:{C['bg_dark']};background:{C['accent']};border-radius:28px;padding:16px 44px;white-space:nowrap}}
.qr{{background:#fff;border-radius:28px;padding:22px;box-shadow:0 14px 40px rgba(0,0,0,.35);text-align:center}}
.qr img{{width:300px;height:300px;display:block}}
.qr div{{font-size:30px;font-weight:800;color:{C['card_title']};margin-top:8px}}
.char img{{width:420px;display:block;filter:drop-shadow(0 14px 30px rgba(0,0,0,.35))}}
.vhead{{font-size:56px;font-weight:900;color:#fff;white-space:nowrap;text-shadow:0 6px 24px rgba(0,0,0,.45)}}
.vhead em{{font-style:normal;color:{C['accent']}}}
.slogan{{font-size:64px;font-weight:900;color:#fff;letter-spacing:4px;direction:ltr;white-space:nowrap;text-shadow:0 6px 24px rgba(0,0,0,.45)}}
.slogan span{{color:{C['accent']}}} .slogan i{{font-style:normal;color:{C['highlight']}}}
.cq{{font-size:104px;font-weight:900;color:#fff;line-height:1.1;text-align:center;text-shadow:0 8px 30px rgba(0,0,0,.45);max-width:980px}}
.cq em{{font-style:normal;color:{C['highlight']}}}
.vals{{display:flex;gap:26px;direction:rtl}}
.val{{width:300px;background:rgba(255,255,255,.96);border-radius:30px;padding:26px 18px;text-align:center;box-shadow:0 14px 40px rgba(0,0,0,.35);border-top:12px solid {C['accent']}}}
.val .i{{font-size:76px;line-height:1}} .val p{{font-size:40px;font-weight:800;color:{C['card_title']};margin-top:12px;line-height:1.2}}
"""
LN = LT.get("line", "#E4E9DD")   # light theme: card borders (Carmel default)
IRGB = hexrgb(LT.get("ink", "#2B2C76")) if LIGHT else (43, 44, 118)   # light theme: shadows in the ink colour (Carmel: navy 43,44,118)
IR = ",".join(map(str, IRGB))
if LIGHT:   # light theme: navy text on a light background; <em> = Carmel teal, <b> = navy on a yellow marker
    INK, SOFT, EM, MK = LT.get("ink", "#2B2C76"), LT.get("ink_soft", "#3A4A5A"), LT.get("em", "#066758"), LT.get("marker", "#FFDE17")
    CSS += f"""
.big,.mid,.cq,.vhead,.contact,.slogan{{color:{INK};text-shadow:none}}
.sub{{color:{SOFT}}}
.big em,.mid em,.sub em,.vhead em{{color:{EM}}}
.big b,.mid b,.sub b,.cq em,.cq b{{color:{INK};background:linear-gradient(transparent 58%,{MK} 58%,{MK} 92%,transparent 92%);padding:0 6px}}
.slogan i{{color:{EM}}}
.plate{{filter:none;padding:10px}}
.card{{box-shadow:0 14px 40px rgba({IR},.16);border:3px solid {LN}}}
.val{{box-shadow:0 12px 32px rgba({IR},.16);border:3px solid {LN};border-top:12px solid {C['accent']}}}
.qr{{box-shadow:0 12px 32px rgba({IR},.16);border:3px solid {LN}}}
.char img{{filter:drop-shadow(0 12px 22px rgba({IR},.22))}}
.course{{color:#fff;background:{INK}}}
.tile{{border:6px solid #fff;box-shadow:0 12px 30px rgba({IR},.2)}}
"""


def card(ic, h, p, sm=False):
    return f'<div class="card{" sm" if sm else ""}"><div class="ic">{ic}</div><div><h3>{h}</h3><p>{p}</p></div></div>'


# ---------------------------------------------------------------- narration (optional)
# spec "voice": {"h0": "voice/h0.mp3", "h1": ..., "intro": ..., "d0".."dN": ..., "q": ..., "ex": ..., "warn": ..., "take": ..., "end": ...}
VOICE = {k: (BASE / v) for k, v in SPEC.get("voice", {}).items()}
for k, f in VOICE.items():
    if not f.exists(): raise SystemExit(f"missing voice file {k}: {f}")
def _vdur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True, check=True).stdout)
VDUR = {k: _vdur(f) for k, f in VOICE.items()}
VLEAD = 0.3; VTAIL = 0.7; VPLACE = []   # (key, start seconds)
def need(key, beats, lead_beats=0):
    """Scene length in beats: at least `beats`, long enough for its narration line (rounded up to an even number)."""
    if key not in VDUR: return beats
    n = math.ceil((VDUR[key] + VLEAD + VTAIL) / B + lead_beats); n += n % 2
    return max(beats, n)
def say(key, beat, extra=0.0):
    if key in VOICE: VPLACE.append((key, beat * B + VLEAD + extra))


# ---------------------------------------------------------------- timeline (beats)
S = SPEC; SP = {}; SCENES = []; SECTIONS = []
SP["tile"] = f'<div class="tile">{ICON}</div>'
SP["series"] = f'<div class="series">{SERIES} · <bdi>{PROG or "Microsoft"}</bdi></div>'
if _character(): SP["char"] = f'<div class="char"><img src="{_character().as_uri()}"></div>'
SP["vhead"] = f'<div class="vhead">{ICON} <em>{SERIES}</em> · <bdi>{PROG or "Microsoft"}</bdi></div>'
if COURSE:
    import qrcode
    qp = WORK / "qr.png"; qrcode.make(COURSE["url"], border=1, box_size=12).save(qp)
    SP["course"] = f'<div class="course">🎓 {COURSE["name"]}</div>'
    SP["qr"] = f'<div class="qr"><img src="{qp.as_uri()}"><div>לפרטים ולהרשמה</div></div>'
b = 0
COVER = S.get("cover")   # {"q": "the question the video answers?", "value": [[icon, short text] x3]} – the video opens with it (Carmel)
if COVER:
    L = need("cover", 10)
    SP["cq"] = f'<div class="cq">{COVER["q"]}</div>'
    SP["vals"] = '<div class="vals">' + "".join(f'<div class="val"><div class="i">{ic}</div><p>{t}</p></div>' for ic, t in COVER["value"][:3]) + '</div>'
    SCENES.append((b, b + L, "text", [("cq", b, b + L, 540, 370 if LIGHT else 330), ("vals", b + 2, b + L, 540, 800 if LIGHT else 780)])); SECTIONS.append(("cover", b, b + L)); say("cover", b); b += L
HOOKS = S["hook"][:1] if COVER else S["hook"][:2]   # with a cover the opening keeps one pain scene (length stays 60–100 s)
for k, scene in enumerate(HOOKS):
    items = []; L = need(f"h{k}", 8)
    ys = [400, 660] if len(scene) == 2 else [540]
    for j, (cls, html) in enumerate(scene):
        n = f"h{k}{j}"; SP[n] = f'<div class="{cls}">{html}</div>'; items.append((n, b + 2 * j, b + L, 540, ys[j]))
    if k == 0 and not COVER: items += [("tile", b, b + L, 540, 150)] + ([("series", b + 0.5, b + L, 540, 870)] if TAG else [])
    elif k == 0 and TAG: items.append(("series", b + 0.5, b + L, 540, 870))
    elif "char" in SP: items.append(("char", b + 1, b + L, 165, 870))
    SCENES.append((b, b + L, "text", items)); say(f"h{k}", b); b += L
SECTIONS.append(("hook", SECTIONS[-1][2] if COVER else 0, b))
it = S["intro"]; L = need("intro", 8, 1)
SP["ik"] = f'<div class="pill">{it["kicker"]}</div>'; SP["in"] = f'<div class="big">{it["name"]}</div>'; SP["is"] = f'<div class="sub">{it["sub"]}</div>'
SCENES.append((b, b + L, "text", [("ik", b, b + L, 540, 260), ("in", b + 1, b + L, 540, 540), ("is", b + 2, b + L, 540, 780)])); SECTIONS.append(("intro", b, b + L)); say("intro", b + 1); b += L
d0 = b; states = []; cams = []; caps = []; points = []; ND = len(S["demo"])
for j, st in enumerate(S["demo"]):
    n = need(f"d{j}", st.get("beats", 8)); cx, cy, z = st.get("cam", [0.5, 0.5, 1.0])
    states.append((b, st["state"])); SP[f"st{j}"] = f'<div class="step">שלב {j + 1} מתוך {ND}</div>'
    pt = st.get("point") or ([cx, cy] if z > 1.05 else None)
    points.append((b, b + n, pt))
    cams += [(b, cx, cy, z), (b + n - 1.5, cx, cy, z * 1.04)]
    if st.get("cap"): SP[f"k{j}"] = f'<div class="pill">{st["cap"]}</div>'; caps.append((f"k{j}", b, b + n))
    say(f"d{j}", b); b += n
SCENES.append((d0, b, "screen", dict(states=states, cam=cams, caps=caps, points=points))); SECTIONS.append(("demo", d0, b, [q[0] for q in states]))
ex = S["example"]; L = need("q", 6)
SP["ex0"] = f'<div class="mid">{ex["q"]}</div>'
SCENES.append((b, b + L, "text", [("ex0", b, b + L, 540, 540)])); SECTIONS.append(("question", b, b + L)); say("q", b); b += L
items = []; L = need("ex", 18, 1); step = max(5, (L - 4) // 3)
for j, (ic, h, p) in enumerate(ex["cards"][:3]):
    SP[f"e{j}"] = card(ic, h, p); items.append((f"e{j}", b + 1 + step * j, b + L, 540, ([320, 575, 830] if LIGHT else [280, 540, 800])[j], "right"))
SCENES.append((b, b + L, "text", items)); SECTIONS.append(("example", b, b + L, [it_[1] for it_ in items])); say("ex", b + 1); b += L
wa = S["warn"]; SP["w0"] = '<div class="mid">⚠️ חשוב לדעת</div>'; L = need("warn", 22)
items = [("w0", b, b + L, 540, 245 if LIGHT else 130)]
wc = wa["cards"][:3]; ys = ({1: [500], 2: [430, 690], 3: [400, 600, 800]} if LIGHT else {1: [450], 2: [370, 640], 3: [320, 530, 740]})[len(wc)]
wstep = max(4, (L - 10) // 3)
for j, (ic, h, p) in enumerate(wc):
    SP[f"w{j + 1}"] = card(ic, h, p, True); items.append((f"w{j + 1}", b + 3 + wstep * j, b + L, 540, ys[j], "right"))
SP["wt"] = f'<div class="pill">{wa["tip"]}</div>'; items.append(("wt", max(b + 15, b + L - 7), b + L, 540, 950 if LIGHT else 905))
SCENES.append((b, b + L, "text", items)); SECTIONS.append(("warn", b, b + L, [it_[1] for it_ in items])); say("warn", b); b += L
t1, t2 = S["takeaway"][:2]; L = need("take", 16)
SP["m1"] = f'<div class="mid">{t1}</div>'; SP["m2"] = f'<div class="mid">{t2}</div>'
SCENES.append((b, b + L, "text", [("m1", b, b + L, 540, 390), ("m2", b + 4, b + L, 540, 660)])); SECTIONS.append(("takeaway", b, b + L)); say("take", b); b += L
ec = BRAND["end_card"]
SP["logo"] = f'<div class="plate"><img src="{(BRAND_DIR / LOGO_FILE).as_uri()}"></div>'
SLOGAN = BRAND.get("slogan")   # fixed closing line, part of the logo on the last slide
if SLOGAN: SP["slogan"] = '<div class="slogan">' + SLOGAN + '</div>'
SP["title"] = f'<div class="big" style="font-size:120px">{BRAND["name"]}</div>' if not ec.get("title") else f'<div class="mid">{ec["title"]}</div>'   # brand end_card.title replaces the name under the logo (Guy: the logo already carries his name)
SP["o1"] = '<div class="sub">' + ec.get("offer", "סדנאות מעשיות ב-Copilot,<br>Excel ו-Power BI") + '</div>'   # end card line without a course (brand end_card.offer; Carmel default)
if ec.get("contact_lines"): SP["o3"] = '<div class="contact">' + "".join(f"<div>{x}</div>" for x in ec["contact_lines"]) + "</div>"   # a profile without contact lines shows none
L = need("end", 24, 1)
END_TALK = b + 0.5 + (VDUR.get("end", 0) + VLEAD) / B + 0.5   # contact line appears after the narrator finishes
END0 = b; SCENES.append((b, b + L, "end", None)); SECTIONS.append(("end", b, b + L)); say("end", b + 0.5); b += L
TOTAL_BEATS = b; DUR = TOTAL_BEATS * B


def write_chapters(path):
    """YouTube / website table of contents: chapters.json [{"t": seconds, "mmss": "00:00", "title": ...}] – first at 0:00, each ≥ 10 s.
    Titles come from spec "chapter_titles" {section: title} – content-specific titles in the style of Carmel's example
    (Tzafnat 14.12 item 8, https://www.youtube.com/watch?v=dXXG8X2cxtI): the question of the video, then what each part shows
    with the feature's name, e.g. "00:00 - כיצד משתמשים באאוטלוק ב-Meeting Insights?", "00:32 - הצגת מסמכים בפגישה בעזרת Meeting Insights".
    Sections: cover, hook, intro, demo, question, example, warn, takeaway, end. With brand "chapter_titles_required" a generic
    or missing title stops the build."""
    given = SPEC.get("chapter_titles", {})
    generic = {"השאלה של הסרטון", "הבעיה", "הדגמה שלב אחר שלב", "ומה עוד אפשר לעשות?", "חשוב לדעת", "השורה התחתונה", "לסיום"}
    names = {"cover": "השאלה של הסרטון", "hook": "הבעיה", "intro": re.sub("<[^>]+>", "", S["intro"]["name"]).strip(),
             "demo": "הדגמה שלב אחר שלב", "question": "ומה עוד אפשר לעשות?", "example": "ומה עוד אפשר לעשות?",
             "warn": "חשוב לדעת", "takeaway": "השורה התחתונה", "end": "לסיום"}
    names.update({k: re.sub("<[^>]+>", "", v).strip() for k, v in given.items()})
    if "example" not in given and "question" in given: names["example"] = names["question"]
    out = []
    for sec in SECTIONS:
        t = round(sec[1] * B); title = names.get(sec[0], sec[0])
        if out and title == out[-1]["title"]: continue
        if out and t - out[-1]["t"] < 10:
            if sec[0] == "demo": out[-1]["title"] = title; out[-1]["sec"] = "demo"   # the demo chapter always shows (it absorbs a short intro before it)
            continue
        out.append({"t": t, "title": title, "sec": sec[0]})
    out[0]["t"] = 0
    while len(out) > 1 and DUR - out[-1]["t"] < 10: out.pop()
    if BRAND.get("chapter_titles_required"):
        bad = [c["sec"] for c in out if c["title"] in generic or (c["sec"] not in given and not (c["sec"] == "example" and "question" in given))]
        if bad: raise SystemExit(f"chapter_titles missing or generic for {bad} – write a content-specific title for each (STYLE.md, YouTube)")
    for c in out: c["mmss"] = f'{c["t"] // 60:02d}:{c["t"] % 60:02d}'; c.pop("sec", None)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"); print("chapters", path, len(out))


def write_srt(path):
    """captions.srt for YouTube (CC, off by default): the narration's "show" words with their timings, ≤ 2 lines per cue,
    and a run of English words always on its own line so it does not mix with the Hebrew (Tzafnat 14.12 items 3–7)."""
    def ts(x):
        ms = int(round(x * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    def latin(w): return any("a" <= c.lower() <= "z" for c in w)   # "ב-SharePoint" counts as English too: it goes on the English line
    cues = []
    for key, t0 in VPLACE:
        ws = [w for w in CAPS.get(key, []) if str(w[0]).strip()]
        cur = []
        def nlines(ws_):
            n, prev = 0, None
            for x in ws_:
                l = latin(str(x[0]))
                if l != prev: n += 1; prev = l
            return n
        for w in ws:
            if cur and (nlines(cur + [w]) > 2 or len(cur) >= 7 or len(" ".join(str(x[0]) for x in cur + [w])) > 40):
                cues.append((t0, cur)); cur = []
            cur.append(w)
            if str(w[0]).strip()[-1:] in ".?!": cues.append((t0, cur)); cur = []
        if cur: cues.append((t0, cur))
    out = []
    for i, (t0, ws) in enumerate(cues):
        a = t0 + ws[0][1]; z = t0 + ws[-1][2] + 0.4
        if i + 1 < len(cues): z = min(z, cues[i + 1][0] + cues[i + 1][1][0][1])
        lines, run = [], []
        for w in ws:
            wt = str(w[0]).strip()
            if run and latin(wt) != latin(run[-1]): lines.append(run); run = []
            run.append(wt)
        if run: lines.append(run)
        txt = "\n".join(("\u200f" if any("\u0590" <= c <= "\u05ff" for c in " ".join(r)) else "") + " ".join(r) for r in lines)
        out.append(f"{i + 1}\n{ts(a)} --> {ts(max(z, a + 0.5))}\n{txt}\n")
    if VPLACE and not out: raise SystemExit("captions.srt is empty although the video has narration – check spec captions (narration.py)")
    path.write_text("\n".join(out), encoding="utf-8"); print("captions", path, len(out), "cues")

# ---------------------------------------------------------------- synced captions (word by word)
CAPS = SPEC.get("captions", {}); CHUNKS = []        # (t0, t1, [(word, ws, we)], chunk id)
def _wtxt(w):
    w = w.strip().rstrip(".")
    return f"<bdi>{w}</bdi>" if any("a" <= c.lower() <= "z" for c in w) else w
def _chunks(words):
    out, cur = [], []
    for w in words:
        cur.append(w); txt = " ".join(x[0] for x in cur)
        if len(cur) >= 4 or len(txt) >= 22 or w[0].strip()[-1:] in ".?!,:":
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out
for key, t0 in VPLACE:
    ws = [w for w in CAPS.get(key, []) if str(w[0]).strip()]
    for ch in _chunks(ws):
        words = [(w[0], t0 + w[1], t0 + w[2]) for w in ch]; ci = len(CHUNKS)
        lat = [any("a" <= c.lower() <= "z" for c in w[0]) and not any("\u0590" <= c <= "\u05ff" for c in w[0]) for w in words]
        for wi in range(len(words)):
            html, i = [], 0
            while i < len(words):          # consecutive English words stay together, left to right
                j = i + 1
                if lat[i]:
                    while j < len(words) and lat[j]: j += 1
                part = " ".join((f'<span class="on">{words[k][0].strip().rstrip(".")}</span>' if k == wi else words[k][0].strip().rstrip(".")) for k in range(i, j))
                html.append(f"<bdi>{part}</bdi>" if lat[i] else (part if not any("a" <= c.lower() <= "z" for c in part) else f"<bdi>{part}</bdi>" if False else part))
                i = j
            SP[f"c{ci}_{wi}"] = '<div class="cap">' + " ".join(html) + "</div>"
        CHUNKS.append((words[0][1], words[-1][2] + 0.35, words, ci))
for i in range(len(CHUNKS) - 1):
    if CHUNKS[i][1] > CHUNKS[i + 1][0]: CHUNKS[i] = (CHUNKS[i][0], CHUNKS[i + 1][0], CHUNKS[i][2], CHUNKS[i][3])


def render_sprites():
    for name, body in SP.items():
        out = SPR_DIR / f"{name}.png"; f = HTML_DIR / f"{name}.html"
        f.write_text(f'<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>', encoding="utf-8")
        subprocess.run(["google-chrome", "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--window-size=1800,1100",
                        "--virtual-time-budget=3000", "--force-device-scale-factor=1", "--default-background-color=00000000",
                        "--allow-file-access-from-files", f"--screenshot={out}", f.as_uri()], check=True, capture_output=True)
        im = Image.open(out).convert("RGBA")
        bb = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
        if bb is None: raise SystemExit(f"empty sprite {name}")
        if bb[0] < 5 or bb[2] > 1795: print(f"WARNING: sprite {name} touches the edge – text too long, shorten it")
        im.crop((max(0, bb[0] - 40), max(0, bb[1] - 40), min(1800, bb[2] + 40), min(1100, bb[3] + 40))).save(out)


SPRC = {}
def spr(n):
    if n not in SPRC: SPRC[n] = Image.open(SPR_DIR / f"{n}.png").convert("RGBA")
    return SPRC[n]
IMGC = {}
def img(n):
    if n not in IMGC: IMGC[n] = Image.open(STATES / f"{n}.png").convert("RGB")
    return IMGC[n]


def load_audio(f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "1", "-ar", str(MUSIC.SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(float)


def music(path, seconds):
    song = MUSIC.Song(MP); mus = song.render(SECTIONS, TOTAL_BEATS)
    print(f"music: {MP['he']} ({MP['style']}), {BPM} bpm, seed {MP['seed']}")
    if not VPLACE:
        MUSIC.write(path, mus); return
    sr = MUSIC.SR; n = len(mus); voice = np.zeros(n); spans = []
    for key, t0 in VPLACE:                       # place every line with numpy (no ffmpeg adelay/amix)
        v = load_audio(VOICE[key]); s0 = int(t0 * sr); e0 = min(n, s0 + len(v))
        if e0 - s0 < len(v) * 0.98: raise SystemExit(f"voice line {key} does not fit in the video")
        voice[s0:e0] += v[:e0 - s0]; spans.append((key, s0, e0))
    # ducking: music down ~10 dB while the narrator speaks (60 ms attack, 400 ms release)
    act = np.zeros(n)
    for _, s0, e0 in spans: act[s0:e0] = 1
    att, rel = int(0.06 * sr), int(0.4 * sr)
    k_rel = np.exp(-np.arange(rel) / (rel / 4)); env = np.convolve(act, k_rel)[:n]
    env = np.minimum(1, np.convolve(env, np.ones(att) / att, "same"))
    duck = 1 - 0.68 * env
    mus = mus * duck[:, None]
    # balance: narration ~10 dB above the ducked music
    vm = np.concatenate([voice[s0:e0] for _, s0, e0 in spans]); mm = np.concatenate([mus[s0:e0].mean(1) for _, s0, e0 in spans])
    v_rms = np.sqrt((vm ** 2).mean()); m_rms = np.sqrt((mm ** 2).mean())
    mus *= (v_rms / 10 ** (10 / 20)) / m_rms
    out = mus + voice[:, None]
    out /= np.abs(out).max() / 0.9
    tmp = WORK / "mix_raw.wav"; MUSIC.write(tmp, out)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(sr), str(path)], check=True)
    # check: every narration line is present in the final track (voice energy where each line was placed)
    fin = load_audio(path); bad = []
    for key, s0, e0 in spans:
        seg = voice[s0:e0]; seg_f = fin[s0:e0]
        if np.sqrt((seg ** 2).mean()) < 1e-3 or np.sqrt((seg_f ** 2).mean()) < 1e-3: bad.append(key)
    if bad: raise SystemExit(f"narration lines missing in the mix: {bad}")
    print(f"narration: {len(spans)} lines placed and verified, ducking on, loudness -16 LUFS")


def ease_back(x):
    c1, c3 = 1.70158, 2.70158; x = min(1, max(0, x)); return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def bt(x): return x * B
def punch(now, amt=0.03): return 1 + amt * math.exp(-((now % B) / B) * 7)


def put_sprite(canvas, name, cx, cy, t_in, t_out, now, max_w=980, slide=None, max_h=None):
    if now < t_in or now >= t_out: return
    im = spr(name); base = min(1.0, max_w / im.width)
    if max_h: base = min(base, max_h / im.height)
    a = ease_back((now - t_in) / 0.28); o = 1.0
    if t_out - now < 0.12: o = (t_out - now) / 0.12
    s = base * max(0.05, a) * (0.85 + 0.15 * o)
    w, hh = max(1, int(im.width * s)), max(1, int(im.height * s))
    sp = im.resize((w, hh), Image.BILINEAR)
    if o < 1: sp.putalpha(sp.getchannel("A").point(lambda v: int(v * o)))
    dx = int((1 - min(1, (now - t_in) / 0.25)) ** 2 * 800) if slide == "right" else 0
    canvas.alpha_composite(sp, (int(cx - w / 2 + dx), int(cy - hh / 2)))


class Background:
    def __init__(self):
        if LIGHT: return self._light()
        y, x = np.mgrid[0:H * 2, 0:W * 2]; g = np.zeros((H * 2, W * 2, 3))
        for cx, cy, col, r in [(700, 700, hexrgb(C["bg_mid"]), 900), (1500, H * 2 - 500, hexrgb(C["bg_deep"]), 900)]:
            d = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * r ** 2)); g += d[..., None] * np.array(col) * 0.85
        g += np.array(hexrgb(C["bg_dark"])) * 0.55; g += (((x + y) // 40 % 2 == 0) * 5)[..., None]
        self.img = Image.fromarray(np.clip(g, 0, 255).astype("uint8")); self.acc = Image.new("RGB", (W, H), hexrgb(C["accent"]))
    def _light(self):
        """Light Carmel background: off-white with soft green and navy glows and faint diagonal lines (Tzafnat 14.12 items 2, 11)."""
        y, x = np.mgrid[0:H * 2, 0:W * 2].astype(np.float32); g = np.zeros((H * 2, W * 2, 3), np.float32) + np.array(hexrgb(LT.get("bg_base", "#F7F9F4")), np.float32)
        for cx, cy, col, r, k in [(650, 650, LT.get("tint_green", "#8DC63F"), 700, 0.22), (1550, H * 2 - 450, LT.get("tint_navy", "#2B2C76"), 800, 0.10),
                                  (1700, 500, LT.get("tint_third", "#066758"), 600, 0.08)]:
            d = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * r ** 2))[..., None] * k
            g = g * (1 - d) + np.array(hexrgb(col), np.float32) * d
        g -= (((x + y) // 46 % 2 == 0) * 3)[..., None]
        self.img = Image.fromarray(np.clip(g, 0, 255).astype("uint8")); self.acc = Image.new("RGB", (W, H), hexrgb(C["accent"]))
    def at(self, now):
        ox = int(W * 0.3 + 250 * math.sin(now * 0.6)); oy = int(H * 0.3 + 250 * math.cos(now * 0.45))
        im = self.img.crop((ox, oy, ox + W, oy + H)); pulse = math.exp(-((now % B) / B) * 6) * 0.18
        if pulse > 0.01: im = Image.blend(im, self.acc, pulse * (0.08 if LIGHT else 0.25))
        return im.convert("RGBA")


def lerp_keys(keys, now):
    if now <= keys[0][0]: return keys[0][1:]
    for (t0, *a), (t1, *bb) in zip(keys, keys[1:]):
        if now <= t1:
            k = ease((now - t0) / (t1 - t0)) if t1 > t0 else 1
            return tuple(x + (y - x) * k for x, y in zip(a, bb))
    return keys[-1][1:]


def view_box(src, cx, cy, zoom, w, h):
    sw, sh = src.size; vw = sw / zoom; vh = vw * h / w
    if vh > sh: vh = sh; vw = vh * w / h
    x0 = min(max(0, cx * sw - vw / 2), sw - vw); y0 = min(max(0, cy * sh - vh / 2), sh - vh)
    return x0, y0, vw, vh


def view(src, cx, cy, zoom, w, h):
    x0, y0, vw, vh = view_box(src, cx, cy, zoom, w, h)
    return src.crop((int(x0), int(y0), int(x0 + vw), int(y0 + vh))).resize((w, h), Image.LANCZOS if vw > w else Image.BICUBIC)


CARD = (40, 195, 1040, 860) if LIGHT else (40, 36, 1040, 820); CAP_Y = 945 if LIGHT else 900; SUB_Y = 1030   # light: the demo window starts below the logo
LOGO_ZONE = (330, 190)   # light theme, square video: the logo sits at the top left (170, 88, 290 wide); nothing else enters x < 330, y < 190 (Tzafnat 14.12 item 10, Guy 15.12.2026)
CARD_MASK = Image.new("L", (W, H), 0); ImageDraw.Draw(CARD_MASK).rounded_rectangle(CARD, 30, fill=255)


def make_cursor():
    k = 4; im = Image.new("RGBA", (52 * k, 72 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(5, 5), (5, 54), (17, 43), (26, 64), (35, 60), (26, 39), (43, 39)]
    d.polygon([(x * k, y * k) for x, y in pts], fill=(255, 255, 255, 255), outline=(10, 10, 10, 255), width=3 * k)
    return im.resize((62, 86), Image.LANCZOS)
CURSOR = make_cursor()
SPOT = {}
def spotlight(canvas, px, py, a):
    if "m" not in SPOT:
        y, x = np.mgrid[0:2 * H, 0:2 * W]; d = np.hypot(x - W, y - H)
        SPOT["m"] = Image.fromarray((np.clip((d - 170) / 110, 0, 1) * 115).astype("uint8"))
    m = SPOT["m"].crop((int(W - px), int(H - py), int(W - px) + W, int(H - py) + H))
    m = ImageChops.multiply(m, CARD_MASK)
    if a < 1: m = m.point(lambda v: int(v * a))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 255)); ov.putalpha(m); canvas.alpha_composite(ov)


def put_static(canvas, name, cx, cy, max_w=1040, scale=1.0, alpha=1.0):
    im = spr(name); sc = min(scale, max_w / im.width)
    sp = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR) if sc != 1 else im
    if alpha < 1: sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    canvas.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)))


def caption_at(now):
    """(sprite name, alpha) of the caption to show now, or None."""
    for t0, t1, words, ci in CHUNKS:
        if t0 <= now < t1:
            wi = max([i for i, w in enumerate(words) if now >= w[1]] or [0])
            return f"c{ci}_{wi}", min(1, (now - t0) / 0.08, (t1 - now) / 0.08)
    return None


def screen_card(canvas, im):
    x0, y0, x1, y1 = CARD
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0 + 10, y0 + 16, x1 + 10, y1 + 16), 30, fill=IRGB + (45,) if LIGHT else (0, 0, 0, 90)); canvas.alpha_composite(sh)
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 30, fill=255)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); lay.paste(im, (0, 0), mask); canvas.alpha_composite(lay, (x0, y0))


def frame(BG, now):
    si = max(i for i, s in enumerate(SCENES) if now >= bt(s[0])); s0, s1, kind, data = SCENES[si]
    canvas = BG.at(now)
    if kind == "text":
        for sp in data:
            name, a, b_, cx, cy = sp[:5]; slide = sp[5] if len(sp) > 5 else None
            eh = 290 if LIGHT else 330
            mh = {"w1": 220, "w2": 220, "w3": 220, "e0": eh, "e1": eh, "e2": eh, "tile": 210, "char": 400, "series": 150}.get(name)
            if LIGHT:   # keep every text clear of the logo: one that would reach it moves down
                im = spr(name); sc = min(1.0, 980 / im.width, (mh / im.height) if mh else 1.0)
                ink = im.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox() or (0, 0, im.width, im.height)   # the visible part, without padding and shadow
                if cx + (ink[0] - im.width / 2) * sc < LOGO_ZONE[0]: cy = max(cy, LOGO_ZONE[1] + (im.height / 2 - ink[1]) * sc)
            put_sprite(canvas, name, cx, cy, bt(a), bt(b_), now, max_w=980, slide=slide, max_h=mh)
    elif kind == "screen":
        x0, y0, x1, y1 = CARD; w, h = x1 - x0, y1 - y0
        cx, cy, z = lerp_keys([(bt(k[0]), *k[1:]) for k in data["cam"]], now); z *= punch(now, 0.012)
        st = data["states"]; cur = max(i for i, q in enumerate(st) if now >= bt(q[0]))
        im = view(img(st[cur][1]), cx, cy, z, w, h); since = now - bt(st[cur][0])
        if cur > 0 and since < 0.25: im = Image.blend(view(img(st[cur - 1][1]), cx, cy, z, w, h), im, ease(since / 0.25))
        screen_card(canvas, im)
        src = img(st[cur][1]); x0b, y0b, vw, vh = view_box(src, cx, cy, z, w, h)
        def to_canvas(pt): return (x0 + (pt[0] * src.width - x0b) / vw * w, y0 + (pt[1] * src.height - y0b) / vh * h)
        pa, pb, pt = data["points"][cur]
        if pt:
            prev = data["points"][cur - 1][2] if cur > 0 else None
            p1 = to_canvas(pt); p0 = to_canvas(prev) if prev else ((x0 + x1) / 2, (y0 + y1) / 2)
            k = ease((since - 0.15) / 0.6); px, py = p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k
            sa = ease((since - 0.85) / 0.35) * min(1, max(0, (bt(pb) - now) / 0.3))
            if sa > 0.01: spotlight(canvas, p1[0], p1[1], sa)
            kc = (since - 0.85) / 0.5
            if 0 <= kc < 1:
                rp = Image.new("RGBA", canvas.size, (0, 0, 0, 0)); r = 18 + 70 * kc
                ImageDraw.Draw(rp).ellipse((p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r), outline=hexrgb(C["highlight"]) + (int(230 * (1 - kc)),), width=8)
                canvas.alpha_composite(rp)
            press = 0.88 if 0.8 <= since < 0.95 else 1.0
            cur_im = CURSOR if press == 1 else CURSOR.resize((int(CURSOR.width * press), int(CURSOR.height * press)))
            canvas.alpha_composite(cur_im, (int(px - 6), int(py - 6)))
        put_static(canvas, f"st{cur}", 880, 80 if LIGHT else 86, max_w=320)
        prog = (now - bt(st[0][0])) / (bt(s1) - bt(st[0][0]))
        bar = ImageDraw.Draw(canvas)
        bar.rounded_rectangle((x0 + 20, y1 + 12, x1 - 20, y1 + 22), 5, fill=IRGB + (40,) if LIGHT else (255, 255, 255, 70))
        bar.rounded_rectangle((x1 - 20 - (x1 - x0 - 40) * min(1, prog), y1 + 12, x1 - 20, y1 + 22), 5, fill=hexrgb(C["accent"]) + (255,))
        for name, a, b_ in data["caps"]: put_sprite(canvas, name, 540, CAP_Y, bt(a), bt(b_), now, max_w=1020)
    elif kind == "end":
        e, z = END0, TOTAL_BEATS
        if COURSE:
            put_sprite(canvas, "logo", 540, 165, bt(e), bt(z), now, max_w=470)
            put_sprite(canvas, "slogan" if SLOGAN else "title", 540, 340, bt(e + .5), bt(z), now, max_w=900 if SLOGAN else 760)
            put_sprite(canvas, "course", 540, 480, bt(e + 1.5), bt(z), now, max_w=1000)
            put_sprite(canvas, "qr", 600, 720, bt(e + 2.5), bt(z), now, max_h=330)
            if "char" in SP: put_sprite(canvas, "char", 190, 760, bt(e + 1), bt(z), now, max_h=400)
            if "o3" in SP: put_sprite(canvas, "o3", 540, 960, bt(max(e + 4, END_TALK)), bt(z), now, max_w=900, max_h=150)
        else:
            put_sprite(canvas, "logo", 540, 250, bt(e), bt(z), now, max_w=560)
            put_sprite(canvas, "slogan" if SLOGAN else "title", 540, 500, bt(e + .5), bt(z), now, max_w=900)
            put_sprite(canvas, "o1", 540, 690, bt(e + 2), bt(z), now, max_w=980)
            if "o3" in SP: put_sprite(canvas, "o3", 540, 900, bt(e + 4), bt(z), now, max_w=900)
    since = now - bt(s0)
    if since < 0.15 and si > 0:
        canvas = Image.blend(canvas, Image.new("RGBA", canvas.size, (255, 255, 255, 255)), 0.5 * (1 - since / 0.15))
    return canvas


VW, VH = 1080, 1920
VMASK = Image.new("L", (1000, 1000), 0); ImageDraw.Draw(VMASK).rounded_rectangle((0, 0, 999, 999), 40, fill=255)


def stripe(im, y, h):
    """The four Carmel colours as a thin line (as in Carmel's email signature)."""
    cols = LT.get("stripe") or [C["bg_deep"], C["accent"], C["bg_mid"], C["highlight"]]; d = ImageDraw.Draw(im); w = im.width / (2 * len(cols))
    for i in range(2 * len(cols)): d.rectangle((int(i * w), y, int((i + 1) * w), y + h), fill=hexrgb(cols[i % len(cols)]) + (255,))


def square_out(sq, now):
    out = sq.copy(); c = caption_at(now) if BURN else None
    if now < bt(END0):   # brand logo at the top all the way (the end card has the big one); light theme: big and in colour (Tzafnat 14.12 item 10)
        if LIGHT: put_static(out, "logo", 170, 88, max_w=290)
        else: put_static(out, "logo", 100, 62, max_w=170)
    if LIGHT: stripe(out, H - 10, 10)
    if c: put_static(out, c[0], 540, SUB_Y, max_w=1050, alpha=c[1])
    return out


def vertical_out(BG, sq, now):
    bg = BG.at(now).resize((VH, VH), Image.BILINEAR).crop(((VH - VW) // 2, 0, (VH - VW) // 2 + VW, VH))
    if LIGHT:   # logo at the top, big and in colour (Tzafnat 14.12 item 10); no captions in the picture (items 3–7)
        put_static(bg, "logo", 540, 165, max_w=380)
        put_static(bg, "in", 540, 345, max_w=1000, scale=0.7)
        top = 470
    else:
        if TAG: put_static(bg, "vhead", 540, 120, max_w=1000)
        put_static(bg, "in", 540, 250 if TAG else 190, max_w=1000, scale=0.75)
        top = 380
    sh = Image.new("RGBA", bg.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((52, top + 18, 1052, top + 1018), 40, fill=IRGB + (50,) if LIGHT else (0, 0, 0, 110)); bg.alpha_composite(sh)
    lay = Image.new("RGBA", (1000, 1000), (0, 0, 0, 0)); lay.paste(sq.resize((1000, 1000), Image.BILINEAR), (0, 0), VMASK); bg.alpha_composite(lay, (40, top))
    c = caption_at(now) if BURN else None
    if c: put_static(bg, c[0], 540, 1540, max_w=1050, scale=1.25, alpha=c[1])
    if LIGHT and "course" in SP and now < bt(END0): put_static(bg, "course", 540, 1640, max_w=960, scale=0.85)
    d = ImageDraw.Draw(bg); d.rounded_rectangle((80, 1840, 1000, 1852), 6, fill=IRGB + (40,) if LIGHT else (255, 255, 255, 60))
    d.rounded_rectangle((1000 - 920 * min(1, now / DUR), 1840, 1000, 1852), 6, fill=hexrgb(C["accent"]) + (255,))
    if LIGHT: stripe(bg, VH - 12, 12)
    else: put_static(bg, "logo", 540, 1730, max_w=300)
    return bg


def _shot(html, out, w, h, name):
    f = HTML_DIR / name; f.write_text(html, encoding="utf-8")
    subprocess.run(["google-chrome", "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={w},{h}",
                    "--virtual-time-budget=3000", "--force-device-scale-factor=1", "--allow-file-access-from-files", f"--screenshot={out}", f.as_uri()],
                   check=True, capture_output=True)


def thumbnail(out):
    """YouTube thumbnail 1280x720. With a "cover" in the spec: the question + a 3-item value infographic (Carmel, 06.12/08.12)."""
    st = SPEC.get("thumb_state") or S["demo"][len(S["demo"]) // 2]["state"]
    it = S["intro"]; logo = (BRAND_DIR / LOGO_FILE).as_uri()
    shot = (STATES / (st + '.png')).as_uri()
    head = f"""<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>{FONT_FACE}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{overflow:hidden;position:relative;font-family:'Heebo',Arial,sans-serif;direction:rtl;
background:radial-gradient(circle at 78% 25%,{C['bg_mid']},{C['bg_dark']} 72%)}}
em{{font-style:normal;color:{C['highlight']}}} b{{color:{C['accent']}}}
bdi{{unicode-bidi:isolate;direction:ltr}}
.lg img{{display:block;filter:drop-shadow(0 8px 20px rgba(0,0,0,.35))}}
"""
    if COVER and LIGHT:   # light Carmel thumbnail: colour logo at the top, the question, the 3 values (Tzafnat 14.12)
        INK, EM, MK = LT.get("ink", "#2B2C76"), LT.get("em", "#066758"), LT.get("marker", "#FFDE17")
        cols = LT.get("stripe") or [INK, C["accent"], EM, MK]
        vals = "".join(f'<div class="v"><div class="i">{ic}</div><p>{t}</p></div>' for ic, t in COVER["value"][:3])
        html = f"""<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>{FONT_FACE}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1280px;height:720px;overflow:hidden;position:relative;font-family:'Heebo',Arial,sans-serif;direction:rtl;
background:radial-gradient(circle at 15% 85%,rgba({','.join(map(str, hexrgb(LT.get('tint_green', '#8DC63F'))))},.28),transparent 45%),radial-gradient(circle at 90% 10%,rgba({','.join(map(str, hexrgb(LT.get('tint_navy', '#2B2C76'))))},.10),transparent 45%),{LT.get('bg_base', '#F7F9F4')}}}
bdi{{unicode-bidi:isolate;direction:ltr}}
.lg{{position:absolute;right:56px;top:36px}} .lg img{{height:120px;display:block}}
.q{{position:absolute;right:60px;top:180px;width:1160px;font-size:76px;font-weight:900;color:{INK};line-height:1.1}}
.q em,.q b{{color:{INK};background:linear-gradient(transparent 58%,{MK} 58%,{MK} 92%,transparent 92%);padding:0 6px;font-style:normal}}
.vs{{position:absolute;right:60px;bottom:58px;display:flex;gap:22px}}
.v{{width:250px;background:#fff;border-radius:24px;padding:16px 14px;text-align:center;border:3px solid {LN};border-top:10px solid {C['accent']};box-shadow:0 12px 30px rgba({IR},.16)}}
.v .i{{font-size:54px;line-height:1}} .v p{{font-size:29px;font-weight:800;color:{INK};margin-top:8px;line-height:1.15}}
.st{{position:absolute;left:0;right:0;bottom:0;height:14px;display:flex}} .st i{{flex:1}}
</style></head><body><div class="lg"><img src="{logo}"></div><div class="q">{COVER['q']}</div><div class="vs">{vals}</div>
<div class="st">{"".join(f'<i style="background:{cols[k % len(cols)]}"></i>' for k in range(8))}</div></body></html>"""
    elif COVER:
        vals = "".join(f'<div class="v"><div class="i">{ic}</div><p>{t}</p></div>' for ic, t in COVER["value"][:3])
        html = head + f"""body{{width:1280px;height:720px}}
.q{{position:absolute;right:60px;top:60px;width:1160px;font-size:78px;font-weight:900;color:#fff;line-height:1.08;text-shadow:0 8px 26px rgba(0,0,0,.45)}}
.vs{{position:absolute;right:60px;bottom:60px;display:flex;gap:22px}}
.v{{width:250px;background:#fff;border-radius:24px;padding:18px 14px;text-align:center;border-top:10px solid {C['accent']};box-shadow:0 14px 34px rgba(0,0,0,.35)}}
.v .i{{font-size:56px;line-height:1}} .v p{{font-size:30px;font-weight:800;color:{C['card_title']};margin-top:8px;line-height:1.15}}
.lg{{position:absolute;left:56px;bottom:56px}} .lg img{{height:150px}}
</style></head><body><div class="q">{COVER['q']}</div><div class="vs">{vals}</div><div class="lg"><img src="{logo}"></div></body></html>"""
    else:
        tag_html = f'<div class="s">{ICON} {SERIES} · <bdi>{PROG or "Microsoft"}</bdi></div>' if TAG else ""
        html = head + f"""body{{width:1280px;height:720px}}
.t{{position:absolute;right:56px;top:54px;width:640px}}
.s{{display:inline-block;font-size:34px;font-weight:800;color:{C['bg_dark']};background:{C['accent']};border-radius:40px;padding:8px 28px}}
h1{{font-size:96px;font-weight:900;color:#fff;line-height:1.02;margin-top:26px;text-shadow:0 8px 26px rgba(0,0,0,.45)}}
h1 em{{color:{C['accent']}}}
.shot{{position:absolute;left:44px;top:92px;width:560px;border-radius:22px;border:7px solid #fff;transform:rotate(-3deg);box-shadow:0 20px 50px rgba(0,0,0,.5)}}
.lg{{position:absolute;right:56px;bottom:36px}} .lg img{{height:110px}}
</style></head><body><img class="shot" src="{shot}">
<div class="t">{tag_html}<h1>{it['name']}</h1></div><div class="lg"><img src="{logo}"></div></body></html>"""
    _shot(html, out, 1280, 720, "thumb.html"); print("thumbnail", out)


def site_cover_html(title, shot, waves, icons=(), view=(680, 0, 0), font_face=FONT_FACE):
    """The page behind site_cover(). The file is 1024x1024, but the website shows only the middle 16:9 band (y 224-800), and on the
    category page a white title bar covers the top of that band (down to about y 365). So the title sits at y 380-610 and the screen under it. The logo waves sit at the top middle of the square (y 84-165), like the other covers in the site's gallery (Tzafnat, 23.12.2026). view = the screen's width and its offset inside the 680x470 panel."""
    dark, mid, deep = C.get("site_bg", "#14163F"), C["bg_mid"], C["bg_deep"]
    chips = "".join(f'<div class="ic i{i}">{x}</div>' for i, x in enumerate(list(icons)[:2]))
    return f"""<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>{font_face}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1024px;height:1024px;overflow:hidden;position:relative;font-family:'Heebo',Arial,sans-serif;direction:rtl;
background:radial-gradient(circle at 12% 66%,{mid} 0,transparent 46%),radial-gradient(circle at 90% 34%,{deep} 0,transparent 52%),{dark}}}
.dots{{position:absolute;inset:0;background:radial-gradient(rgba(255,255,255,.10) 2px,transparent 2.6px) 0 0/38px 38px}}
.w{{position:absolute;top:84px;left:50%;transform:translateX(-50%);width:430px;filter:drop-shadow(0 0 5px rgba(255,255,255,.75)) drop-shadow(0 0 14px rgba(255,255,255,.35))}}
.t{{position:absolute;top:378px;left:44px;right:44px;height:236px;display:flex;align-items:center;justify-content:center}}
h1{{font-size:98px;font-weight:900;color:#fff;line-height:1.14;text-align:center;text-wrap:balance;text-shadow:0 6px 22px rgba(0,0,0,.45)}}
h1 em{{font-style:normal;background:linear-gradient(90deg,{C['accent']},{C['highlight']});-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 4px 14px rgba(0,0,0,.45));-webkit-box-decoration-break:clone;box-decoration-break:clone;text-shadow:none}}
.p{{position:absolute;top:640px;left:172px;width:680px;height:470px;border-radius:22px;border:3px solid {C['accent']};background:#fff url('{shot}') {view[1]:.0f}px {view[2]:.0f}px/{view[0]:.0f}px auto no-repeat;box-shadow:0 0 46px rgba(141,198,63,.45)}}
.ic{{position:absolute;top:672px;width:92px;height:92px;border-radius:24px;background:rgba(255,255,255,.14);border:2px solid rgba(255,255,255,.35);font-size:50px;display:flex;align-items:center;justify-content:center}}
.i0{{right:42px}} .i1{{left:42px}}
bdi{{unicode-bidi:isolate;direction:ltr;white-space:nowrap}}
</style></head><body><div class="dots"></div><img class="w" src="{waves}"><div class="t"><h1>{title}</h1></div><div class="p"></div>{chips}
<script>
function fit(){{var h=document.querySelector('h1'),f=98;h.style.fontSize=f+'px';while((h.offsetHeight>236||h.scrollWidth>936)&&f>44){{f-=2;h.style.fontSize=f+'px'}}}}
fit();document.fonts.ready.then(fit);
</script></body></html>"""


def site_cover(out):
    """Website featured image 1024x1024: strong dark background, the video's question large in the middle and a clear screen from the video under it,
    like the other covers on the site (Tzafnat, 23.12.2026). Only the waves from the logo (Tzafnat, 26.11)."""
    waves = BRAND.get("logo_waves")
    if not waves: return
    st = SPEC.get("thumb_state") or S["demo"][len(S["demo"]) // 2]["state"]
    title = SPEC.get("site_title") or (COVER or {}).get("q") or S["intro"]["name"]
    title = re.sub(r"</?(?!/?(?:em|bdi)\b)[a-z][^>]*>", " ", title)   # keep only the highlight and the direction marks
    # the part of the screen that this step shows in the video, large enough to read; only the top 160 px of the panel are seen on the website
    cx, cy, z = next((d.get("cam") for d in S["demo"] if d["state"] == st and d.get("cam")), None) or (0.5, 0.35, 1.2)
    with Image.open(STATES / (st + ".png")) as im: ratio = im.height / im.width
    w = 680 * min(max(z, 1.3), 1.8); h = w * ratio
    view = (w, min(0, max(674 - w, 337 - cx * w)), min(0, max(464 - h, 90 - cy * h)))
    html = site_cover_html(title, (STATES / (st + ".png")).as_uri(), (BRAND_DIR / waves).as_uri(), [v[0] for v in (COVER or {}).get("value", [])], view)
    _shot(html, out, 1024, 1024, "site_cover.html"); print("site cover", out)


def encoder(path, w, h, wav):
    return subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                             "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "2M" if w == h else "3M", "-bufsize", "4M", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)


def build():
    BG = Background()
    if STILL is not None:
        write_chapters(BASE / SPEC.get("chapters", "chapters.json"))
        sq = frame(BG, STILL)
        out = BASE / f"still_{STILL:06.2f}.png"; square_out(sq, STILL).convert("RGB").save(out)
        vout = BASE / f"still_v_{STILL:06.2f}.png"; vertical_out(BG, sq, STILL).convert("RGB").save(vout); print("still", out, vout); return
    thumbnail(BASE / SPEC.get("thumb", "thumb.png"))
    site_cover(BASE / SPEC.get("site_cover", "site_cover.png"))
    write_chapters(BASE / SPEC.get("chapters", "chapters.json"))
    write_srt(BASE / SPEC.get("captions_file", "captions.srt"))
    wav = WORK / "music.wav"; music(wav, DUR + 0.5)
    out = BASE / SPEC.get("out", "video.mp4"); vout = BASE / SPEC.get("out_vertical", "video_vertical.mp4")
    enc, venc = encoder(out, W, H, wav), encoder(vout, VW, VH, wav)
    for fi in range(int(DUR * FPS)):
        now = fi / FPS; sq = frame(BG, now)
        enc.stdin.write(square_out(sq, now).convert("RGB").tobytes())
        venc.stdin.write(vertical_out(BG, sq, now).convert("RGB").tobytes())
    enc.stdin.close(); venc.stdin.close(); enc.wait(); venc.wait()
    print(f"done {out}  {DUR:.1f}s  {out.stat().st_size / 1e6:.1f}MB | {vout.name} {vout.stat().st_size / 1e6:.1f}MB")


if __name__ == "__main__":
    print(f"timeline: {TOTAL_BEATS} beats = {DUR:.1f}s  ({MP['style']}, {BPM} bpm)")
    if not (40 <= DUR <= 120): print("WARNING: duration outside 40-120 s – adjust demo beats")
    if STILL is None or not all((SPR_DIR / f"{n}.png").exists() for n in SP): render_sprites()
    build()
