"""30-day post plan for a profile with content.type "weekly-mix" (Carmel Hadracha, Guy 20.12.2026).

Usage (through tools/plan.py, same arguments): python3 tools/plan.py carmel <plan.json in/out> [--posts posts.json] [--drafts <folder>] [--today YYYY-MM-DD]
- "used" in plan.json (Guy, 22.12.2026: the posts page keeps only today's post) = the only memory of earlier posts, just what the
  no-repeat checks need: {key, date, program, topic, title, domain, series_no, urls, opening}, newest first. Never the post text,
  the graphic or the video. Built from profiles/<id>/used_seed.json + the "used" already in plan.json + posts.json. Nothing is ever
  dropped from it. "unpublished": true (from --drafts: a post prepared before today that was not published) counts for the opening line only.
- plan.json may be missing or "{}" (first run).
- Every Sun–Thu date from today to today + content.plan.days_ahead gets a row: kind/label from content.days, topic by
  content.topic_rotation (the topic after the previous row's topic that fits the day's kind – content.plan.topic_kinds – and
  has a category in CHANNELS.md).
- Stable: a row that exists is never changed here (new dates are only added). Rows with "locked": true (requested by Tzafnat /
  Eyal through the email-requests task, or by Guy) are never changed by any run except on a new request.
- Detail (Guy, 20.12.2026): every NON-news row in the whole window (content.plan.detail_days, default days_ahead) that has no
  "title" gets "needs_detail": true until the prepare run researches it – so tips, mistakes, adoption tips and ready ideas are
  detailed 30 days ahead, and each day only the new row at the end of the window needs research. News rows ("חידוש יומי") get
  "needs_detail" only within content.plan.news_detail_days (7); further out they stay "חידוש יומי" + program without detail
  (shown that way by the plan page, whose "detail_days" in plan.json = the news window).
- Published rows come from posts.json (links), only for posts dated content.plan.history_from or later; published rows of the
  last 14 days stay as history; other past rows are dropped.
- The plan page is shared with Carmel Hadracha: plan.json holds only what they may see (no preview links, no emails, no notes
  about other routines).
- "rule" in content.plan (Guy, 27.12.2026: an approved change to all posts holds for the new days too): this file still adds the new
  rows by the rotation and prints them in "added" together with "rule"; the prepare run then sets their topic by the rule (PREPARE.md 2C).
Prints a JSON summary. Exit 0.
"""
import json, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from check_opening import opening

REPO = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict(zip(sys.argv[1:], sys.argv[2:]))
prof_id, plan_path = args[0], Path(args[1])
P = json.loads((REPO / "profiles" / prof_id / "profile.json").read_text(encoding="utf-8"))
C = P["content"]; DAYS = C["days"]; CFG = C.get("plan", {})
AHEAD = int(CFG.get("days_ahead", 30))
DETAIL = int(CFG.get("detail_days", AHEAD))                 # non-news rows
NEWS_DETAIL = int(CFG.get("news_detail_days", 7))          # news rows
HIST_FROM = CFG.get("history_from", "0000-00-00")
TK = {k: v for k, v in CFG.get("topic_kinds", {}).items() if not k.startswith("_")}
TOPICS = C["topics"]
today = date.fromisoformat(opts["--today"]) if "--today" in opts else datetime.now(ZoneInfo("Asia/Jerusalem")).date()
txt = plan_path.read_text(encoding="utf-8") if plan_path.exists() else ""
plan = json.loads(txt) if txt.strip() else {}
posts = json.loads(Path(opts["--posts"]).read_text(encoding="utf-8")) if "--posts" in opts and Path(opts["--posts"]).exists() else []
WD = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
HE = {"sun": "ראשון", "mon": "שני", "tue": "שלישי", "wed": "רביעי", "thu": "חמישי"}

# 0. what was already used (topic, URL, opening line, domain) – survives the posts page, which keeps only today's post
seed = REPO / "profiles" / prof_id / "used_seed.json"
used = {}
def remember(p, unpublished=False):
    key = p.get("id") or p.get("key") or p.get("date")
    if not key or (unpublished and key in used and not used[key].get("unpublished")): return
    u = {"key": key, "date": p.get("date")}
    for k in ("program", "topic", "title", "domain", "series_no"):
        if p.get(k): u[k] = p[k]
    u["urls"] = [s["url"] for s in p.get("sources") or [] if s.get("url")]
    u["opening"] = opening(p.get("text") or "")
    if unpublished: u["unpublished"] = True
    used[key] = u
for u in (json.loads(seed.read_text(encoding="utf-8")) if seed.exists() else []) + plan.get("used", []):
    used[u["key"]] = u
if "--drafts" in opts:
    for f in sorted(Path(opts["--drafts"]).glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("text") and d.get("status") != "published" and d.get("date", "") < today.isoformat(): remember(d, unpublished=True)
for p in posts: remember(p)
used = sorted(used.values(), key=lambda u: (u["date"], u.get("series_no") or 0, u["key"]), reverse=True)
published = [u for u in used if not u.get("unpublished")]

KIND_KEY = {v["kind"]: k for k, v in DAYS.items()}

# topics that have a category/playlist in CHANNELS.md (first column of the mapping table)
cat_topics = set()
cm = P.get("channels_map")
if cm and (REPO / cm).exists():
    for line in (REPO / cm).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|", line)
        if m and not set(m.group(1)) <= set("-: ") and m.group(1) != "נושא":
            cat_topics |= {t.strip() for t in m.group(1).split(",")}

def fits(topic, kind):
    ok_kinds = TK.get(topic)
    return (ok_kinds is None or kind in ok_kinds) and (not cat_topics or topic in cat_topics)

rows = {r["date"]: r for r in plan.get("rows", [])}

# 1. published rows from posts.json (from history_from on)
seen = set()
for p in posts:
    d = p.get("date")
    if not d or d in seen or d < HIST_FROM: continue
    seen.add(d)
    key = WD[date.fromisoformat(d).weekday()]
    r = rows.get(d) or {"date": d, "weekday": HE.get(key, ""), "kind": p.get("kind", ""),
                        "label": DAYS.get(KIND_KEY.get(p.get("kind", ""), ""), {}).get("label", ""), "topic": p.get("topic", "")}
    r.update({"status": "published", "title": p.get("title", r.get("title", "")),
              "links": {k: p.get(k) for k in ("video", "short", "facebook", "linkedin", "site") if p.get(k)}})
    if p.get("topic"): r["topic"] = p["topic"]
    r.pop("needs_detail", None); r.pop("preview", None); rows[d] = r

# 2. past rows: keep published history (14 days), drop the rest
rows = {d: r for d, r in rows.items()
        if date.fromisoformat(d) >= today or (r.get("status") == "published" and date.fromisoformat(d) >= today - timedelta(days=14))}

# 3. add new dates up to today + AHEAD (Sun–Thu), topic rotation
def prev_topic(before):
    for d in sorted(rows, reverse=True):
        if d < before and rows[d].get("topic") in TOPICS and rows[d].get("status") != "cancelled":
            return rows[d]["topic"]
    for p in published:                  # newest first
        if p.get("topic") in TOPICS: return p["topic"]
    return None
def next_topic(prev, kind):
    i = TOPICS.index(prev) if prev in TOPICS else -1
    for j in range(1, len(TOPICS) + 1):
        t = TOPICS[(i + j) % len(TOPICS)]
        if fits(t, kind): return t
    return TOPICS[(i + 1) % len(TOPICS)]
added = []
for i in range(AHEAD + 1):
    d = today + timedelta(days=i); key = WD[d.weekday()]
    if key not in DAYS or key in C.get("no_post_days", []): continue
    ds = d.isoformat()
    if ds in rows: continue
    kind = DAYS[key]["kind"]; added.append(ds)
    rows[ds] = {"date": ds, "weekday": HE[key], "kind": kind, "label": DAYS[key]["label"],
                "topic": next_topic(prev_topic(ds), kind), "status": "planned", "title": "", "desc": ""}

# 4. detail window
for d, r in rows.items():
    if r.get("status") in ("published", "cancelled"):
        r.pop("needs_detail", None); continue
    win = NEWS_DETAIL if r.get("kind") == "news" else DETAIL
    if date.fromisoformat(d) <= today + timedelta(days=win) and not r.get("title"): r["needs_detail"] = True
    else: r.pop("needs_detail", None)

out = {"profile": prof_id, "updated": datetime.now(ZoneInfo("Asia/Jerusalem")).strftime("%Y-%m-%d %H:%M"), "today": today.isoformat(),
       "days_ahead": AHEAD, "detail_days": NEWS_DETAIL, "detail_days_other": DETAIL, "rows": [rows[d] for d in sorted(rows)], "used": used}
plan_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"today": rows.get(today.isoformat()), "added": added, "rule": CFG.get("rule"),
                  "needs_detail": [d for d, r in sorted(rows.items()) if r.get("needs_detail")],
                  "locked": [d for d, r in sorted(rows.items()) if r.get("locked")],
                  "used": len(used), "used_dates": sorted({u["date"] for u in published})[-5:],
                  "last_domains": [u.get("domain") for u in published[:3]],
                  "next_series_no": max([u.get("series_no") or 0 for u in published] or [0]) + 1,
                  "rows": len(rows)}, ensure_ascii=False, indent=1))
