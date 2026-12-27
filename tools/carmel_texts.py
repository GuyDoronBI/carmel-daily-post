#!/usr/bin/env python3
"""Check the Carmel post text and build the texts that are published on Carmel's channels (Tzafnat 21.12, Guy 21.12.2026).

Usage:
  python3 tools/carmel_texts.py --check <draft.json>                     PREPARE.md section 3 / 8 (before the draft is saved)
  python3 tools/carmel_texts.py <draft.json> <YouTube link> <out folder>  PUBLISH_YOUTUBE.md (before publishing)

Reads "text", "yt_title" and "yt_desc" of the draft. Writes (UTF-8, no trailing newline):
- post.txt      – the post text as is: Facebook description, posts.json, the daily email. No video link in it.
- linkedin.txt  – opening line, empty line, "קישור לסרטון:", the YouTube link, empty line, the rest of the text.
- yt_title.txt  – yt_title + " #Shorts", displayed right to left.
- yt_desc.txt   – yt_desc, every Hebrew line displayed right to left. The website uses yt_desc of the draft, NOT this file.
Right to left on YouTube: YouTube shows the text in the direction of its interface, so in an English interface Hebrew lines are
scrambled. Every line with Hebrew starts with U+2067 (right-to-left isolate) and ends with U+2069, except when it ends with a
link or a hashtag: nothing invisible may touch those (the end of the line closes the isolate anyway).
Exit 1 = failed step (publish nothing); the reason is printed.
"""
import json
import re
import sys
from pathlib import Path

RLI, PDI = "\u2067", "\u2069"
MARKS = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069]")
HEB = re.compile("[\u0590-\u05ff]")
URL = re.compile(r"https?://\S+")
LI_HEAD = "קישור לסרטון:"
TAG = "#כרמל_הדרכה"  # in every post (Tzafnat, Guy 27.12.2026)


def fail(msg):
    print(f"carmel texts: FAILED – {msg}")
    sys.exit(1)


def rtl_line(line):
    if not HEB.search(line):
        return line
    last = line.split()[-1]
    return RLI + line + ("" if URL.match(last) or last.startswith("#") else PDI)


def rtl(text):
    return "\n".join(rtl_line(l) for l in MARKS.sub("", text).split("\n"))


def check_text(text):
    if "{{" in text or "}}" in text:
        fail('יש בטקסט "{{" – בפוסט של כרמל אין קישור לסרטון, הוא נוסף בלינקדאין בזמן הפרסום')
    if re.search(r"סרטון ההדגמה:|גרסה לנייד|youtube\.com/(watch|shorts)|youtu\.be/", text):
        fail('יש בטקסט שורת "סרטון ההדגמה" / "גרסה לנייד" או קישור לסרטון – להוריד')
    lines = [l.strip() for l in text.split("\n")]
    full = [l for l in lines if l]
    if len(full) < 5 or not full[-1].startswith("#"):
        fail("השורה האחרונה צריכה להיות ההאשטגים")
    src = [i for i, l in enumerate(full) if l.startswith("📖")]
    course = [i for i, l in enumerate(full) if "ctraining.co.il" in l]
    if len(src) != 1:
        fail(f'שורת המקור (📖) מופיעה {len(src)} פעמים (צריך פעם אחת)')
    if not course:
        fail("אין קישור לקורס או לעמוד הקטגוריה של כרמל")
    if course[-1] > src[0]:
        fail("הקישור לקורס של כרמל צריך להופיע לפני המקור הרשמי")
    tail = full[src[0] + 1:-1]
    if not URL.search(full[src[0]]) and not tail:
        fail("אין קישור בשורת המקור הרשמי")
    if any(not URL.fullmatch(l) for l in tail):
        fail("המקור הרשמי צריך להיות החלק האחרון בפוסט: אחריו מותרים רק הקישורים שלו וההאשטגים")


def check_tag(text):
    """Only with --check (before the draft is saved): a post that is already prepared is never held back for it."""
    tags = text.rstrip().split("\n")[-1].split()
    if not tags or tags[0] != TAG or text.count(TAG) != 1:
        fail(f"שורת ההאשטגים צריכה להתחיל ב-{TAG}, פעם אחת, ואחריו 5 האשטגים באנגלית")
    if len(tags) != 6 or any(not re.fullmatch(r"#[A-Za-z0-9]+", x) for x in tags[1:]):
        fail(f"אחרי {TAG} צריכים להיות 5 האשטגים באנגלית")


def linkedin(text, video):
    lines = text.strip("\n").split("\n")
    rest = "\n".join(lines[1:]).lstrip("\n")
    out = f"{lines[0]}\n\n{LI_HEAD}\n{video}\n\n{rest}"
    if out.count(video) != 1 or out.replace(f"{LI_HEAD}\n{video}\n\n", "", 1) != f"{lines[0]}\n\n{rest}":
        fail("טקסט הלינקדאין שונה מהמקור במשהו מלבד הקישור לסרטון")
    if len(out) > 3000:
        fail(f"טקסט הלינקדאין ארוך מ-3,000 תווים ({len(out)})")
    return out


def youtube(title, desc):
    t = rtl(title.strip() + " #Shorts")
    if len(t) > 100:
        fail(f"הכותרת ליוטיוב ארוכה מ-100 תווים, כולל #Shorts וסימני הכיוון ({len(t)})")
    d = rtl(desc)
    if MARKS.sub("", d) != MARKS.sub("", desc) or URL.findall(d) != URL.findall(MARKS.sub("", desc)):
        fail("התיאור ליוטיוב השתנה במשהו מלבד סימני הכיוון")
    if len(d.encode("utf-8")) > 5000:
        fail(f"התיאור ליוטיוב ארוך מ-5,000 בתים ({len(d.encode('utf-8'))})")
    if "<" in d + t or ">" in d + t:
        fail("יוטיוב לא מקבל את התווים < ו-> בכותרת ובתיאור")
    toc = re.findall(r"(?m)^\u2067?(\d{1,2}):(\d\d) - \S", d)
    secs = [int(m) * 60 + int(s) for m, s in toc]
    if len(secs) < 3 or secs[0] != 0 or secs != sorted(set(secs)):
        fail("תוכן העניינים צריך לפחות 3 שורות, להתחיל ב-00:00 ולהיות בסדר עולה")
    return t, d


def main():
    a = sys.argv[1:]
    chk = len(a) == 2 and a[0] == "--check"
    if not chk and len(a) != 3:
        print(__doc__)
        sys.exit(2)
    draft = json.loads(Path(a[1] if chk else a[0]).read_text(encoding="utf-8"))
    video = "https://www.youtube.com/shorts/XXXXXXXXXXX" if chk else a[1]
    if not re.fullmatch(r"https://www\.youtube\.com/shorts/[\w-]{11}", video):
        fail(f"הקישור לסרטון לא נראה כמו קישור ל-Shorts: {video}")
    text = draft.get("text") or ""
    check_text(text)
    if chk:
        check_tag(text)
    li = linkedin(text, video)
    t, d = youtube(draft.get("yt_title") or "", draft.get("yt_desc") or "")
    if chk:
        print("carmel texts: OK (check)")
        return
    out = Path(a[2])
    out.mkdir(parents=True, exist_ok=True)
    for name, s in (("post.txt", text), ("linkedin.txt", li), ("yt_title.txt", t), ("yt_desc.txt", d)):
        (out / name).write_text(s, encoding="utf-8")
    print(f"carmel texts: OK – linkedin {len(li)} chars, title {len(t)}, description {len(d)} -> {out}")


if __name__ == "__main__":
    main()
