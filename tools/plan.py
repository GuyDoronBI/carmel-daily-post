"""30-day video plan for a profile with content.type "personal-mix" (Guy, 20.12.2026).

Usage: python3 tools/plan.py <profile> <plan.json in/out> [--posts posts.json] [--today YYYY-MM-DD]
- plan.json may be missing or "{}" (first run).
- Keeps every row that is already planned (the plan stays stable from day to day); only adds the new dates at the end.
- Marks rows as published from posts.json (links), drops past rows that were not published (their idea goes back to the pool),
  keeps published rows of the last 14 days as history.
- Weekday -> kind from profile content.days. business/zoom rows take the next unused idea from profiles/<id>/IDEAS.json
  (+ plan "extra_ideas"), with variety: a business row alternates Claude / Copilot and its domain differs from the previous 2 rows.
- news rows: only "חידוש טכנולוגי" without detail; rows within content.plan.news_detail_days get "needs_detail": true until the
  prepare run researches them and fills "title"/"desc" (status "ready").
Prints a JSON summary: rows needing detail, today's row, pool left. Exit 0.

Profile with content.type "weekly-mix" (Carmel, Guy 20.12.2026) – see tools/plan_carmel.py, called from here.
"""
import json, sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict(zip(sys.argv[1:], sys.argv[2:]))
prof_id, plan_path = args[0], Path(args[1])
P = json.loads((REPO / "profiles" / prof_id / "profile.json").read_text(encoding="utf-8"))
if P["content"].get("type") == "weekly-mix":
    import runpy; runpy.run_path(str(REPO / "tools" / "plan_carmel.py"), run_name="__main__"); sys.exit(0)
C = P["content"]; DAYS = C["days"]; CFG = C.get("plan", {})
AHEAD = int(CFG.get("days_ahead", 30)); NEWS_DETAIL = int(CFG.get("news_detail_days", 7))
today = date.fromisoformat(opts["--today"]) if "--today" in opts else datetime.now(ZoneInfo("Asia/Jerusalem")).date()
IDEAS = json.loads((REPO / P["ideas"]).read_text(encoding="utf-8"))
plan = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path.exists() and plan_path.read_text(encoding="utf-8").strip() else {}
posts = json.loads(Path(opts["--posts"]).read_text(encoding="utf-8")) if "--posts" in opts and Path(opts["--posts"]).exists() else []
WD = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
HE = {"sun": "ראשון", "mon": "שני", "tue": "שלישי", "wed": "רביעי", "thu": "חמישי"}

rows = {r["date"]: r for r in plan.get("rows", [])}
pool = {"business": IDEAS.get("business", []) + [x for x in plan.get("extra_ideas", []) if x.get("kind", "business") == "business"],
        "zoom": IDEAS.get("zoom", []) + [x for x in plan.get("extra_ideas", []) if x.get("kind") == "zoom"]}
used = set(plan.get("used_ideas", []))

# 1. published rows from posts.json (date + kind); posts without a row get one (manual runs, history)
by_date = {}
for p in posts:
    by_date.setdefault(p.get("date"), []).append(p)
for d, ps in by_date.items():
    p = ps[0]
    r = rows.get(d) or {"date": d, "weekday": HE.get(WD[date.fromisoformat(d).weekday()], ""), "kind": p.get("kind", "")}
    r.update({"status": "published", "title": p.get("title", r.get("title", "")),
              "links": {k: p.get(k) for k in ("video", "short", "facebook", "linkedin") if p.get(k)}})
    if p.get("idea_id"): r["idea_id"] = p["idea_id"]
    if r.get("idea_id"): used.add(r["idea_id"])
    r.pop("needs_detail", None); rows[d] = r

# 2. past rows: keep published history (14 days), drop the rest (their idea goes back to the pool)
keep = {}
for d, r in rows.items():
    dd = date.fromisoformat(d)
    if dd < today:
        if r.get("status") == "published" and dd >= today - timedelta(days=14): keep[d] = r
    else:
        keep[d] = r
rows = keep

# 3. add new dates up to today + AHEAD (Sun–Thu)
taken = {r.get("idea_id") for r in rows.values() if r.get("idea_id")} | used
def last_business(before):
    return [r for d, r in sorted(rows.items()) if d < before and r.get("kind") == "business"][-2:]
def pick(kind, d):
    cands = [x for x in pool[kind] if x["id"] not in taken]
    if not cands: return None
    if kind == "business":
        prev = last_business(d)
        def score(x):
            s = 0
            if prev and x.get("tool") == prev[-1].get("tool"): s += 2          # alternate Claude / Copilot
            if any(x.get("domain") == r.get("domain") for r in prev): s += 1   # domain differs from the previous 2
            return s
        cands.sort(key=score)   # stable: keeps the pool order inside each score
    else:
        prevz = [r for dd, r in sorted(rows.items()) if dd < d and r.get("kind") == "zoom"][-1:]
        if prevz: cands.sort(key=lambda x: 1 if x.get("program") == prevz[0].get("program") else 0)
    return cands[0]
for i in range(AHEAD + 1):
    d = today + timedelta(days=i); key = WD[d.weekday()]
    if key not in DAYS: continue
    ds = d.isoformat()
    if ds in rows: continue
    kind = DAYS[key]["kind"]
    r = {"date": ds, "weekday": HE[key], "kind": kind, "label": DAYS[key]["label"], "status": "planned"}
    if kind == "news":
        r.update({"title": "חידוש טכנולוגי", "desc": ""})
    else:
        x = pick(kind, ds)
        if x:
            taken.add(x["id"])
            r.update({"idea_id": x["id"], "title": x["title"], "desc": x["desc"], "tool": x.get("tool", ""),
                      "program": x.get("program", ""), "domain": x.get("domain", "")})
        else:
            r.update({"title": "(רעיון חדש – יתווסף בהכנה)", "desc": "", "needs_idea": True})
    rows[ds] = r

# 4. news detail window
for d, r in rows.items():
    if r.get("kind") == "news" and r.get("status") != "published":
        within = date.fromisoformat(d) <= today + timedelta(days=NEWS_DETAIL)
        if within and not r.get("desc"): r["needs_detail"] = True
        else: r.pop("needs_detail", None)

out = {"profile": prof_id, "updated": datetime.now(ZoneInfo("Asia/Jerusalem")).strftime("%Y-%m-%d %H:%M"), "today": today.isoformat(),
       "days_ahead": AHEAD, "news_detail_days": NEWS_DETAIL,
       "rows": [rows[d] for d in sorted(rows)], "used_ideas": sorted(used), "extra_ideas": plan.get("extra_ideas", [])}
plan_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
left = {k: len([x for x in v if x["id"] not in taken]) for k, v in pool.items()}
print(json.dumps({"today": rows.get(today.isoformat()), "needs_detail": [d for d, r in sorted(rows.items()) if r.get("needs_detail")],
                  "needs_idea": [d for d, r in sorted(rows.items()) if r.get("needs_idea")], "pool_left": left,
                  "pool_low": any(v < 6 for v in left.values())}, ensure_ascii=False, indent=1))
