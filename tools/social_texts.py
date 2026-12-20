#!/usr/bin/env python3
"""Build the Facebook and LinkedIn texts for Guy's own profiles (PUBLISH_SOCIAL.md, Guy 20.12.2026).

Same format as Carmel's accounts (PUBLISH_YOUTUBE.md 3A):
- Facebook: the post text exactly as in posts.json – the YouTube link stays at the end, on the line
  "🎬 סרטון ההדגמה: <link>" right before the hashtags.
- LinkedIn: first line exactly "קישור לסרטון:", second line the YouTube link alone, an empty line,
  then the rest of the text WITHOUT the "🎬 סרטון ההדגמה: ..." line (and without the extra empty line it leaves).

Usage: python3 tools/social_texts.py <posts.json> <KEY> <out folder>
  KEY = the entry's "id", or its "date" when it has no id.
Writes <out>/facebook.txt and <out>/linkedin.txt (UTF-8, no trailing newline) and prints OK.
Exit 1 (= failed step, publish nothing) if a check fails: no entry, no YouTube link, "{{" left in the text,
the video line missing or not exactly once, the link not on line 2 of the LinkedIn text, other text changed,
LinkedIn text over 3,000 characters.
"""
import json
import re
import sys
from pathlib import Path

VIDEO_LINE = re.compile(r"^🎬\s*סרטון ההדגמה:\s*(\S+)\s*$")
LI_HEAD = "קישור לסרטון:"


def fail(msg):
    print(f"social texts: FAILED – {msg}")
    sys.exit(1)


def build(text, video):
    if "{{" in text or "}}" in text:
        fail('יש בטקסט "{{" שלא הוחלף')
    lines = text.split("\n")
    idx = [i for i, l in enumerate(lines) if VIDEO_LINE.match(l.strip())]
    if len(idx) != 1:
        fail(f'שורת "🎬 סרטון ההדגמה" מופיעה {len(idx)} פעמים (צריך פעם אחת)')
    i = idx[0]
    link = VIDEO_LINE.match(lines[i].strip()).group(1)
    if link != video:
        fail(f"הקישור בשורת הסרטון ({link}) שונה מהקישור ב-posts.json ({video})")
    if not re.match(r"^https://(www\.)?(youtube\.com/watch\?v=|youtu\.be/)[\w-]{6,}", video):
        fail(f"הקישור לסרטון לא נראה כמו קישור יוטיוב: {video}")
    facebook = text
    # LinkedIn: remove the video line and ONE empty line next to it (the one before it, else the one after it)
    rest = lines[:i] + lines[i + 1:]
    if i - 1 >= 0 and lines[i - 1].strip() == "":
        rest = lines[:i - 1] + lines[i + 1:]
    elif i + 1 < len(lines) and lines[i + 1].strip() == "":
        rest = lines[:i] + lines[i + 2:]
    body = "\n".join(rest).strip("\n")
    linkedin = f"{LI_HEAD}\n{video}\n\n{body}"
    # checks
    li = linkedin.split("\n")
    if li[0] != LI_HEAD or li[1] != video or li[2] != "":
        fail("שלוש השורות הראשונות של טקסט הלינקדאין לא תקינות")
    if linkedin.count(video) != 1 or facebook.count(video) != 1:
        fail("הקישור לסרטון לא מופיע בדיוק פעם אחת")
    norm = lambda s: re.sub(r"\s+", " ", s).strip()
    if norm(body) != norm("\n".join(lines[:i] + lines[i + 1:])):
        fail("טקסט הלינקדאין שונה מהמקור במשהו מלבד שורת הסרטון")
    if len(linkedin) > 3000:
        fail(f"טקסט הלינקדאין ארוך מ-3,000 תווים ({len(linkedin)})")
    hashtags_fb = facebook.rstrip().split("\n")[-1]
    if not hashtags_fb.lstrip().startswith("#") or not linkedin.rstrip().endswith(hashtags_fb.strip()):
        fail("שורת ההאשטגים לא בסוף הטקסט")
    if not facebook.split("\n")[i + 1:] or not any(l.strip().startswith("#") for l in facebook.split("\n")[i + 1:]):
        fail("בפייסבוק שורת הסרטון צריכה להיות לפני ההאשטגים")
    return facebook, linkedin


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    posts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    key = sys.argv[2]
    entry = next((p for p in posts if p.get("id") == key), None) or \
        next((p for p in posts if p.get("date") == key and not p.get("id")), None)
    if not entry:
        fail(f"אין ב-posts.json פוסט עם המפתח {key}")
    video = (entry.get("video") or "").strip()
    if not video:
        fail("אין קישור יוטיוב (video) בפוסט – הפרסום ביוטיוב לא הסתיים")
    facebook, linkedin = build(entry.get("text") or "", video)
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    (out / "facebook.txt").write_text(facebook, encoding="utf-8")
    (out / "linkedin.txt").write_text(linkedin, encoding="utf-8")
    print(f"social texts: OK – facebook {len(facebook)} chars, linkedin {len(linkedin)} chars -> {out}")


if __name__ == "__main__":
    main()
