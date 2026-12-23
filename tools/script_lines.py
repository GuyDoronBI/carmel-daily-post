"""The script of each planned video, in the plan artifact (Guy, 22.12.2026: "כל סרטון שיקרא את התסריט מהארטיפקט").

A row of plan.json holds:  "script": {"kind": "draft" | "final", "parts": [{"part": "<chapter title>", "text": "<narration>"} x5]}
  parts, in order: 1 the question + the pain · 2 the name of the solution + the demo · 3 more uses · 4 good to know · 5 the message + the fixed end line.
  A "draft" may be corrected by Guy, Tzafnat or Eyal until the night before; the video is then built from it word for word.

Commands (exit 0 = fine; 1 = a problem, printed; 3 = "NONE", today's row has no script):
  today   <profile> <plan.json> [--date YYYY-MM-DD]            print today's script and its estimated length (a final one = already used → NONE;
                                                               a subject in tools/retired.json → RETIRED, exit 1)
  lint    <profile> <plan.json | scripts.json> [--date D]      check draft scripts (structure, length, banned words, repeats)
  missing <profile> <plan.json> [--today D]                    the rows that should have a script and don't, nearest first; rows on a retired feature apart
  add     <profile> <plan.json> <scripts.json>                 add {"YYYY-MM-DD": [parts]} – never touches a row that has a script
  check   <profile> <plan.json> <spec.json> [--date D]         the narration (voice/lines.json "show") = the script, word for word
  final   <profile> <plan.json> <spec.json> [--date D]         after the render: mark the script "final"; no script / changed
                                                               wording → take the text of the finished video
"""
import difflib, json, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
END = {"carmel": "כרמל הדרכה. Learn. Lead. Implement.", "guy": "גיא דורון. פתרונות AI לבעיות עסקיות אמיתיות."}
WORDS = {"carmel": (75, 122), "guy": (75, 108)}       # about 0.78 s per word on finished videos: 60–100 s / 60–90 s
BANNED = [(r"מכירים\s+את\s+(זה|המצב|הסיטואציה|התחושה)", "'מכירים את זה' and its variations"), (r"קרמל", "'קרמל' – write כרמל"),
          (r"חווי(ה|ית|ות)\b", "'חוויה' – write ממשק"), (r"\bשקף|שקפים", "'שקף' – write שקופית"), (r"בעולם המשתנה", "a cliché")]
RETIRED = json.loads((REPO / "tools" / "retired.json").read_text(encoding="utf-8"))["items"]    # features the maker cancelled
MADE = ("prepared", "published")
SCENES = ["cover", "h0", "h1", "intro"] + [f"d{i}" for i in range(20)] + ["q", "ex", "warn", "take", "end"]


def words(t):
    """Words for comparison: no punctuation, no niqqud, no direction marks."""
    t = re.sub(r"[\u0591-\u05C7\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", t or "")
    return [w for w in (re.sub(r"[^\w%+#@/&.-]", "", x).strip(".-") for x in t.split()) if w]


def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def save(p, d): Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
def parts_of(row): return [x for x in ((row or {}).get("script") or {}).get("parts") or [] if (x.get("text") or "").strip()]
def is_final(row): return ((row or {}).get("script") or {}).get("kind") == "final"
def text_of(parts): return " ".join(x["text"].strip() for x in parts)
def retired(*texts):
    """The cancelled features (tools/retired.json) that a title, a description or a script leans on."""
    return [f"a retired feature ({x['since']}): {x['what']} – {x['source']}" for x in RETIRED if any(re.search(x["pattern"], t or "", re.I) for t in texts)]
def of_row(row): return retired((row or {}).get("title"), (row or {}).get("desc"))
def pain(parts):
    """What comes after the opening question in the first part."""
    return " ".join(words(parts[0]["text"].split("?", 1)[-1])) if parts else ""


def problems(prof, parts):
    out = []; t = text_of(parts); n = len(words(t)); lo, hi = WORDS.get(prof, (75, 122))
    if len(parts) != 5: out.append(f"{len(parts)} parts, should be 5")
    if not lo <= n <= hi: out.append(f"{n} words, should be {lo}–{hi}")
    if parts and "?" not in parts[0]["text"]: out.append("part 1 has no question")
    if parts and not parts[0].get("part", "").strip().endswith("?"): out.append("the title of part 1 is not the question")
    if len(parts) == 5:
        if words(t)[-len(words(END[prof])):] != words(END[prof]): out.append("the fixed end line is missing: " + END[prof])
        k = len([s for s in re.split(r"(?<=[.?!])\s+", parts[1]["text"].strip()) if s])
        if not 4 <= k <= 9: out.append(f"part 2 has {k} sentences, should be the solution's name + 4–6 demo steps")
        if "?" not in parts[2]["text"]: out.append("part 3 has no question")
    for x in parts:
        if not x.get("part", "").strip(): out.append("a part without a title")
        if x["part"].strip() in ("השאלה של הסרטון", "הדגמה שלב אחר שלב", "ומה עוד אפשר לעשות?", "חשוב לדעת", "השורה התחתונה"): out.append("a generic title: " + x["part"])
        if len(words(x["text"])) < 9: out.append(f"part '{x['part']}' is under 9 words (a chapter needs 10 seconds)")
        if re.search(r"<[a-z/]", x["text"]): out.append("HTML in the text")
    out += retired(t, *[x.get("part") for x in parts])
    for rx, why in BANNED:
        if re.search(rx, t): out.append("not allowed: " + why)
    if prof == "guy" and re.search(r"כרמל", t): out.append("Guy's own videos never mention Carmel")
    return out


def main():
    a = [x for x in sys.argv[1:]]; o = {}
    while any(x.startswith("--") for x in a):
        i = next(i for i, x in enumerate(a) if x.startswith("--")); o[a[i][2:]] = a[i + 1]; del a[i:i + 2]
    cmd, prof, path = a[0], a[1], a[2]
    P = load(REPO / "profiles" / prof / "profile.json"); C = P["content"]; CFG = C.get("plan", {})
    today = o.get("date") or o.get("today") or datetime.now(ZoneInfo("Asia/Jerusalem")).date().isoformat()
    plan = load(path); rows = {r["date"]: r for r in plan.get("rows", [])}; row = rows.get(today)

    if cmd == "today":
        ps = parts_of(row)
        if is_final(row): print("NONE – the script in today's row belongs to a video that was already made (a second post of the day): write the narration as usual"); sys.exit(3)
        if of_row(row): print("RETIRED – the subject of today's row must be replaced first (PREPARE.md 2C step 3 / CONTENT.md):", "; ".join(of_row(row))); sys.exit(1)
        if not ps: print("NONE – no script in today's row: write the narration as usual"); sys.exit(3)
        n = len(words(text_of(ps)))
        print(json.dumps({"date": today, "title": row.get("title"), "domain": row.get("domain"), "kind": row["script"].get("kind"), "words": n,
                          "about_seconds": round(n * 0.78), "requested_by": row["script"].get("requested_by"), "parts": ps,
                          "notes": problems(prof, ps)}, ensure_ascii=False, indent=1)); return

    if cmd == "lint":
        items = {d: r for d, r in rows.items() if parts_of(r) and r["script"].get("kind") != "final" and r.get("status") not in MADE} if rows else \
                {d: {"script": {"parts": v}} for d, v in plan.items()}
        if "date" in o: items = {today: items[today]}
        bad = 0; seen = {}
        for d in sorted(items):
            ps = parts_of(items[d]); pr = problems(prof, ps) + of_row(items[d]); pn = pain(ps)
            if pn and pn in seen: pr.append("the same opening as " + seen[pn])
            seen[pn] = d; bad += bool(pr)
            print(("FAIL " if pr else "ok   ") + d, len(words(text_of(ps))), "words", "; ".join(pr))
        sys.exit(1 if bad else 0)

    if cmd == "missing":
        ahead, news = int(CFG.get("days_ahead", 30)), int(CFG.get("news_detail_days", 7)); t0 = date.fromisoformat(today); need = []; topic = []; gone = {}
        for d in sorted(rows):
            r = rows[d]; gap = (date.fromisoformat(d) - t0).days
            if gap < 1 or gap > (news if r.get("kind") == "news" else ahead): continue
            if r.get("status") in MADE + ("cancelled",) or parts_of(r): continue
            if of_row(r): gone[d] = "; ".join(of_row(r)); continue
            (need if r.get("title") and r.get("desc") and not r.get("needs_detail") and not r.get("needs_idea") else topic).append(d)
        print(json.dumps({"write_script": need, "no_topic_yet": topic, "retired_subject": gone}, ensure_ascii=False)); return

    if cmd == "add":
        new = load(a[3]); done = []; skipped = []
        for d, ps in sorted(new.items()):
            r = rows.get(d)
            if r is None or parts_of(r) or r.get("status") in MADE + ("cancelled",): skipped.append(d); continue
            pr = problems(prof, ps) + of_row(r)
            if pr: print("FAIL", d, "; ".join(pr)); sys.exit(1)
            r["script"] = {"kind": "draft", "parts": [{"part": x["part"].strip(), "text": x["text"].strip()} for x in ps]}; done.append(d)
        save(path, plan); print(json.dumps({"added": done, "left_as_is": skipped}, ensure_ascii=False)); return

    spec_path = Path(a[3]).resolve(); spec = load(spec_path); lines = load(spec_path.parent / "voice" / "lines.json")
    show = lambda k: (lines[k].get("show") or lines[k]["say"]) if isinstance(lines[k], dict) else lines[k]
    narration = " ".join(show(k) for k in SCENES if k in lines); ps = parts_of(row)
    extra = [k for k in lines if k not in SCENES]
    if extra: print("FAIL: unknown scenes in lines.json:", extra); sys.exit(1)

    if cmd == "check":
        if not ps or is_final(row): print("NONE – no script to check in today's row"); sys.exit(3)
        want, got, end = words(text_of(ps)), words(narration), words(END[prof])
        if want[-len(end):] != end: want += end      # a corrected script may have lost the fixed end line
        if want == got: print(f"OK: the narration is the script, word for word ({len(got)} words)"); return
        print("FAIL: the narration differs from the script in the plan")
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
            if tag != "equal": print(f"  script: «{' '.join(want[i1:i2])}»  narration: «{' '.join(got[j1:j2])}»")
        sys.exit(1)

    if cmd == "final":
        if row is None: print("NONE – no row for", today, "(a manual run on another day): nothing to save"); sys.exit(3)
        if is_final(row): print("NONE – today's row already holds a final script: left as it is"); sys.exit(3)
        end = words(END[prof]); want = words(text_of(ps))
        if ps and want[-len(end):] != end: ps = ps[:-1] + [{"part": ps[-1]["part"], "text": ps[-1]["text"].strip() + " " + END[prof]}]; want = words(text_of(ps))
        if not ps or want != words(narration):
            ct = spec.get("chapter_titles", {}); ds = [k for k in SCENES if re.match(r"d\d", k)]
            groups = [("cover", ["cover", "h0", "h1"]), ("demo", ["intro"] + ds), ("question", ["q", "ex"]), ("warn", ["warn"]), ("takeaway", ["take", "end"])]
            plain = lambda t: re.sub(r"<[^>]+>", "", t or "").strip()
            ps = [{"part": plain(ct.get(g)) or plain(ct.get("hook")), "text": " ".join(show(k).strip() for k in ks if k in lines)} for g, ks in groups]
            ps = [x for x in ps if x["text"]]
        old = row.get("script") or {}
        row["script"] = {**{k: v for k, v in old.items() if k not in ("kind", "parts")}, "kind": "final", "parts": ps}
        save(path, plan); print("final script saved in the row of", today, "–", len(words(text_of(ps))), "words"); return
    sys.exit("unknown command " + cmd)


if __name__ == "__main__":
    main()
