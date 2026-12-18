"""Still pictures for the filmed "how to use this guide" video (how.mp4), drawn with Pillow.

Port of the lost cards_v2.py (which drew HTML in a browser) onto design.py, so the look matches the module videos.

    python3 cards.py how.json --out work/

how.json (same file film.py and assemble.py read):
    {"id": "how",
     "title": {"big": "...", "small": "...", "logo": "cp-logo"},
     "end":   {"big": "...", "small": "..."},
     "scenes": [{"id": "s1", "cap": "...", ...}, ...]}      # the filmed scenes (s0 = title, "end" = end card)

Writes into --out:
    title.png, end.png          1920x1080 title and end cards
    <sid>_bg.png                for every filmed scene: background + window shadow + white panel + caption
    mask.png                    1700x850 rounded-corner mask (L) for the filmed frames (WR corners)
    edge.png                    1920x1080 RGBA: the 1 px white hairline around the window, laid over the frames
    poster.jpg                  1280x720, q90, from the title card
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import design as D  # noqa: E402
from PIL import Image  # noqa: E402


def build(script, out):
    os.makedirs(out, exist_ok=True)
    t = script.get("title") or {"big": script.get("big", ""), "small": script.get("small", "")}
    title = D.title_card(t["big"], t.get("small", ""), t.get("logo", "cp-logo"))
    title.save(os.path.join(out, "title.png"))
    title.resize((1280, 720), Image.LANCZOS).save(os.path.join(out, "poster.jpg"), quality=90)
    e = script.get("end")
    if e:
        D.title_card(e["big"], e.get("small", ""), e.get("logo")).save(os.path.join(out, "end.png"))
    for sc in script["scenes"]:
        sid = sc["id"]
        if sid in ("s0", "end"):
            continue
        D.window_base(sc.get("cap", "")).save(os.path.join(out, f"{sid}_bg.png"))
    D.window_mask().save(os.path.join(out, "mask.png"))
    D.window_edge().save(os.path.join(out, "edge.png"))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    build(json.load(open(a.script, encoding="utf-8")), a.out)
    print("cards ->", a.out)
