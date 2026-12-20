"""Post graphic, 4:5 (1080x1350 PNG) – or a carousel for bundles.
Usage: python3 render.py data.json out.png
data.json (Hebrew; <em> = accent colour, <b> = highlight, <bdi> for English inside Hebrew):
{
  "program": "Copilot",                     # colours / icon / course from ../engine/brand.json "programs"
  "series_no": 13, "date": "05.12.2026",    # "חידוש יומי #13 · 05.12.2026"
  "kicker": "...", "headline": "Copilot נכנס <em>למחלקת הכספים</em>", "subtitle": "...",
  "screenshot": "states/s3.png",            # screen of the feature (relative to data.json), from the video's states
  "focus": [0.5, 0.4],                      # optional – point of the screenshot to keep in view (0..1)
  "bullets": [["title", "line"], x2-3],     # short; old "cards" [{"title","line"}] also work
  "caveat": "...",                          # one short line
  "video": true,                            # adds a caption strip (not a button): "רוצים לראות את זה בפעולה? קישור לסרטון ההדגמה בפוסט"
  "slides": [{"title","line","screenshot","focus"}, ...]   # optional – bundle days: carousel out_1.png (cover) + one slide per item
}
Writes out.png (and out_2.png, out_3.png ... for a carousel). Every text line starts with a Hebrew word."""
import sys, json, subprocess
from pathlib import Path
HERE = Path(__file__).parent
ENGINE = HERE.parent / "engine"
sys.path.insert(0, str(ENGINE))
from apps import FONT_FACE

d = json.load(open(sys.argv[1], encoding="utf-8")); BASE = Path(sys.argv[1]).resolve().parent
out = Path(sys.argv[2]).resolve()
import os
BRAND_DIR = Path(os.environ.get("BRAND_DIR") or (HERE.parent / "profiles" / "carmel" / "brand")).resolve()   # the profile's brand folder
BRAND = json.loads((BRAND_DIR / "brand.json").read_text(encoding="utf-8")); C = dict(BRAND["colors"])
PROG = d.get("program", ""); PT = BRAND.get("programs", {}).get(PROG, {})
if BRAND.get("program_colors", True): C.update(PT.get("colors", {}))   # off for Carmel: brand colours only
ICON = PT.get("icon", "💡"); COURSE = d.get("course") or ({"name": PT["course"], "url": PT["url"]} if PT.get("url") else None)
SLABEL = d.get("series_label", "חידוש יומי")
TAG = BRAND.get("series_tag", True)   # Carmel: false – no "טיפ יומי #N · ..." tag (Tzafnat 06.12/08.12, Guy 12.12.2026)
series = (f'{SLABEL} #{d["series_no"]}' if d.get("series_no") else SLABEL) + (f' · {d["date"]}' if d.get("date") else "")
SHOW_ICON = BRAND.get("graphic_icon", True)       # Carmel: false – no program icon tile at the top left (Tzafnat 14.12.2026, Guy 15.12.2026)
SHOW_URL = BRAND.get("graphic_url", True)         # Carmel: false – no web address on the graphic, a picture is not clickable (Tzafnat 14.12.2026, Guy 15.12.2026)
LIGHT = BRAND.get("theme") == "light"; LT = BRAND.get("light", {})   # Carmel 14.12: light background, colour logo at the top (Tzafnat 14.12 items 10, 11)
LOGO = (BRAND_DIR / (BRAND.get("logo_top") if LIGHT and BRAND.get("logo_top") else BRAND.get("logo_png", "logo.png"))).as_uri()
import re as _re
def _character():
    chars = BRAND.get("characters")
    if chars == []: return None   # a profile without a character (Guy, 20.12.2026)
    chars = chars or [BRAND.get("character", "character.png")]
    m = _re.match(r"(\d+)\.(\d+)\.(\d+)", d.get("date", "")); k = (int(m.group(1)) + 31 * int(m.group(2))) if m else 0
    return BRAND_DIR / chars[k % len(chars)]
CHAR = _character().as_uri() if _character() else None
if BRAND.get("headline_question") and not _re.sub("<[^>]+>", "", d["headline"]).strip().endswith("?"):
    raise SystemExit("headline must be the question of the post, ending with '?' (Tzafnat 14.12 item 9) – use the video's cover question")

if not SHOW_URL:
    _seen = json.dumps([d.get(k) for k in ("kicker", "headline", "subtitle", "bullets", "cards", "caveat")] + [[x.get("title"), x.get("line"), x.get("bullets")] for x in d.get("slides") or []], ensure_ascii=False)
    if _re.search(r"https?://|www\.|ctraining\.co\.il", _seen):
        raise SystemExit("no web address on the graphic (Tzafnat 14.12.2026, Guy 15.12.2026) – links go in the post text only")

CSS = f"""{FONT_FACE}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1350px;font-family:'Heebo',Arial,sans-serif;direction:rtl;color:#fff;overflow:hidden;position:relative;
background:radial-gradient(circle at 85% 8%,{C['bg_mid']} 0,transparent 55%),radial-gradient(circle at 5% 70%,{C['bg_deep']} 0,transparent 60%),{C['bg_dark']}}}
.wrap{{position:relative;padding:48px 60px 0}}
.top{{display:flex;align-items:center;justify-content:space-between}}
.series{{background:{C['accent']};color:{C['bg_dark']};font-weight:800;font-size:30px;padding:9px 26px;border-radius:40px}}
.tile{{width:96px;height:96px;border-radius:26px;background:linear-gradient(145deg,{C['accent']},{C['bg_mid']});display:flex;align-items:center;justify-content:center;font-size:56px;border:4px solid rgba(255,255,255,.55)}}
.kicker{{font-size:30px;font-weight:700;color:{C['highlight']};margin-top:20px}}
h1{{font-size:70px;font-weight:900;line-height:1.08;margin-top:6px}}
h1 em,.b em{{font-style:normal;color:{C['accent']}}} h1 b{{color:{C['highlight']}}}
.sub{{font-size:34px;font-weight:600;color:#fff;margin-top:12px;line-height:1.3}}
.shot{{position:relative;margin-top:26px;height:430px;border-radius:26px;overflow:hidden;border:6px solid #fff;box-shadow:0 22px 50px rgba(0,0,0,.45);background:#fff}}
.shot img{{width:100%;height:100%;object-fit:cover}}
.vcap{{position:absolute;left:0;right:0;bottom:0;background:linear-gradient(0deg,rgba(8,12,34,.92),rgba(8,12,34,.78));padding:14px 28px;font-size:29px;font-weight:700;color:#fff;text-align:right}}
.vcap em{{font-style:normal;color:{C['accent']};font-weight:800}}
.bl{{margin-top:26px;display:flex;flex-direction:column;gap:14px}}
.b{{display:flex;gap:18px;align-items:baseline;font-size:34px;line-height:1.25}}
.b .ck{{flex:none;width:44px;height:44px;border-radius:50%;background:{C['accent']};color:{C['bg_dark']};font-weight:900;font-size:28px;display:flex;align-items:center;justify-content:center;transform:translateY(6px)}}
.b strong{{font-weight:800}} .b span{{color:#E6ECF5;font-weight:500}}
.cav{{margin-top:22px;display:inline-block;background:rgba(0,0,0,.35);border-right:8px solid {C['highlight']};border-radius:12px;padding:10px 22px;font-size:27px;font-weight:700;color:#fff}}
.foot{{position:absolute;bottom:0;left:0;right:0;height:112px;background:#fff;display:flex;align-items:center;gap:26px;padding:0 60px;color:{C['card_title']}}}
.foot img.lg{{height:76px}}
.foot .cta{{font-size:29px;font-weight:800;line-height:1.2}} .foot .cta span{{display:block;font-size:24px;font-weight:700;color:#0B6B57;direction:ltr;text-align:right}}
.char{{position:absolute;left:26px;bottom:84px;height:300px;filter:drop-shadow(0 12px 26px rgba(0,0,0,.4))}}
.num{{position:absolute;left:60px;top:52px;font-size:30px;font-weight:800;background:rgba(255,255,255,.14);border-radius:30px;padding:6px 20px}}
bdi{{unicode-bidi:isolate;direction:ltr}}
"""
if LIGHT:
    INK, SOFT, EM, MK = LT.get("ink", "#2B2C76"), LT.get("ink_soft", "#3A4A5A"), LT.get("em", "#066758"), LT.get("marker", "#FFDE17")
    STRIPE = LT.get("stripe") or [INK, C["accent"], EM, MK]
    def _rgb(h): h = h.lstrip("#"); return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    TG, TN, IR, LN = _rgb(LT.get("tint_green", "#8DC63F")), _rgb(LT.get("tint_navy", "#2B2C76")), _rgb(INK), LT.get("line", "#E4E9DD")   # Carmel defaults = the values that were written here before
    CSS += f"""
body{{color:{INK};background:radial-gradient(circle at 10% 75%,rgba({TG},.26) 0,transparent 50%),radial-gradient(circle at 95% 30%,rgba({TN},.09) 0,transparent 50%),{LT.get('bg_base', '#F7F9F4')}}}
.wrap{{padding:36px 60px 0}}
.top{{display:flex;align-items:center;justify-content:space-between}}
.top img.lg{{height:140px;display:block}}
.tile{{width:84px;height:84px;font-size:48px;border:4px solid #fff;box-shadow:0 10px 24px rgba({IR},.18)}}
.kicker{{color:{EM};margin-top:14px}}
h1{{font-size:68px;color:{INK}}}
h1 em,.b em{{color:{EM}}} h1 b{{color:{INK};background:linear-gradient(transparent 58%,{MK} 58%,{MK} 92%,transparent 92%);padding:0 6px}}
.sub{{color:{SOFT};font-size:32px}}
.shot{{margin-top:22px;height:420px;border:5px solid #fff;box-shadow:0 18px 40px rgba({IR},.22)}}
.b span{{color:{SOFT}}}
.b .ck{{color:#fff;background:{EM}}}
.cav{{background:#fff;color:{INK};border:2px solid {LN};border-right:8px solid {MK}}}
.foot{{background:{INK};color:#fff;height:104px;bottom:12px}}
.foot .cta span{{color:{C['accent']}}}
.stripe{{position:absolute;left:0;right:0;bottom:0;height:12px;display:flex}} .stripe i{{flex:1}}
.char{{bottom:80px;filter:drop-shadow(0 10px 20px rgba({IR},.25))}}
.num{{background:rgba({IR},.10);color:{INK}}}
"""


def shot(src, focus, play):
    if not src: return ""
    fx, fy = (focus or [0.5, 0.4])
    pb = '<div class="vcap">רוצים לראות את זה בפעולה? <em>קישור לסרטון ההדגמה בפוסט</em></div>' if play else ""
    return f'<div class="shot"><img src="{(BASE / src).as_uri()}" style="object-position:{fx * 100:.0f}% {fy * 100:.0f}%">{pb}</div>'


def foot():
    cta = f'🎓 {COURSE["name"]}<span>{COURSE["url"].replace("https://", "").rstrip("/")}</span>' if COURSE else BRAND.get("post_cta_fallback", "")
    if not SHOW_URL: cta = _re.sub(r"<span>.*?</span>", "", cta)   # the course name stays, the address goes; the link itself is in the post text
    if LIGHT:   # the logo is at the top; the footer carries the course, then the four Carmel colours
        st = "".join(f'<i style="background:{STRIPE[k % len(STRIPE)]}"></i>' for k in range(8))
        if not CHAR: return f'<div class="foot"><div class="cta">{cta}</div></div><div class="stripe">{st}</div>'
        return f'<div class="foot" style="padding-left:330px"><div class="cta">{cta}</div></div><div class="stripe">{st}</div><img class="char" src="{CHAR}">'
    return f'<div class="foot"><img class="lg" src="{LOGO}"><div class="cta">{cta}</div></div>' + (f'<img class="char" src="{CHAR}">' if CHAR else "")


def bullets(items):
    return '<div class="bl">' + "".join(f'<div class="b"><div class="ck">✓</div><div><strong>{t}</strong> <span>– {l}</span></div></div>' for t, l in items) + "</div>"


def page(body):
    return f'<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>'


def shoot(html, path):
    tmp = path.with_suffix(".html"); tmp.write_text(html, encoding="utf-8")
    subprocess.run(["google-chrome", "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--window-size=1080,1350",
                    "--virtual-time-budget=3000", "--allow-file-access-from-files", "--force-device-scale-factor=1",
                    "--screenshot=" + str(path), tmp.as_uri()], check=True, capture_output=True)
    tmp.unlink(); print("post", path)


items = d.get("bullets") or [[c["title"], c["line"]] for c in d.get("cards", [])]
slides = d.get("slides") or []
TILE = f'<div class="tile">{ICON}</div>' if SHOW_ICON else ""
head = (f'<div class="top"><img class="lg" src="{LOGO}">{TILE}</div>' if LIGHT
        else f'<div class="top"><div class="series">{ICON} {series}</div>{TILE}</div>' if TAG
        else f'<div class="top" style="justify-content:flex-end">{TILE}</div>')
cover = (f'<div class="wrap">{head}<div class="kicker">{d.get("kicker", "")}</div><h1>{d["headline"]}</h1>'
         + (f'<div class="sub">{d["subtitle"]}</div>' if d.get("subtitle") else "")
         + shot(d.get("screenshot"), d.get("focus"), d.get("video"))
         + (bullets(items[:3]) if not slides else f'<div class="cav">החליקו לכל החידושים ←</div>')
         + (f'<div><div class="cav">⚠️ {d["caveat"]}</div></div>' if d.get("caveat") and not slides else "")
         + '</div>' + foot())
shoot(page(cover), out)
for i, sl in enumerate(slides, 2):
    body = (f'<div class="wrap">{head}<div class="num">{i - 1}/{len(slides)}</div><h1 style="margin-top:28px">{sl["title"]}</h1>'
            f'<div class="sub">{sl.get("line", "")}</div>' + shot(sl.get("screenshot") or d.get("screenshot"), sl.get("focus"), False)
            + (bullets(sl["bullets"][:3]) if sl.get("bullets") else "") + '</div>' + foot())
    shoot(page(body), out.with_name(f"{out.stem}_{i}{out.suffix}"))
