"""Rebuild the whole 30-day plan by an approved change to all posts (Guy, 27.12.2026: "כל הפוסטים 30 יום קדימה ...
אם הם כן מאשרים, אז לבנות מחדש את כל הפוסטים"). Rules and order of work: tasks/carmel/email-requests.md, step 8R.
All or nothing: "apply" writes the new plan only when EVERY row that has to be rebuilt is there and passes every check.

  list  <profile> <plan.json> [--drafts 2026-12-28,...]                       the rows to rebuild, and the rows that stay, with the reason
  apply <profile> <plan.json> <new_rows.json> <out.json> [--drafts ...]       check the new rows and write the new plan to <out.json>
Also [--today YYYY-MM-DD]. --drafts = the dates that have drafts/<date>.json on the posts page (already prepared).
Exit 0 = fine, 1 = problems (printed; nothing is written).

new_rows.json: {"YYYY-MM-DD": {"topic", "title", "desc", "sources": [{"title","url"}], "domain", "parts": [5 script parts], "kind" (only if asked)}}
  a news row further away than content.plan.news_detail_days: {"topic"} alone is enough.
"""
import json, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from script_lines import REPO, load, pain, parts_of, problems, retired, save

HOSTS = ("microsoft.com", "anthropic.com", "claude.com", "claude.ai")


def why_kept(r, drafts, today):
    if r["date"] <= today: return "a past date or today"
    if r["date"] in drafts or r.get("status") in ("prepared", "published"): return "already prepared or published"
    if r.get("status") == "cancelled": return "cancelled by an instruction"
    if r.get("locked"): return "an instruction on this very post" + (f" ({r['requested_by']})" if r.get("requested_by") else "")
    if (r.get("script") or {}).get("requested_by"): return f"a script corrected by an instruction ({r['script']['requested_by']})"
    return None


def main():
    a = sys.argv[1:]; o = {}
    while any(x.startswith("--") for x in a):
        i = next(i for i, x in enumerate(a) if x.startswith("--")); o[a[i][2:]] = a[i + 1]; del a[i:i + 2]
    cmd, prof, plan = a[0], a[1], load(a[2])
    P = load(REPO / "profiles" / prof / "profile.json"); C = P["content"]; CFG = C["plan"]
    today = o.get("today") or datetime.now(ZoneInfo("Asia/Jerusalem")).date().isoformat()
    drafts = {x.strip() for x in o.get("drafts", "").split(",") if x.strip()}
    kept = {r["date"]: why_kept(r, drafts, today) for r in plan["rows"]}
    todo = [r for r in plan["rows"] if not kept[r["date"]]]
    near = (date.fromisoformat(today) + timedelta(days=int(CFG.get("news_detail_days", 7)))).isoformat()

    if cmd == "list":
        print(json.dumps({"rebuild": [{"date": r["date"], "kind": r["kind"], "topic": r.get("topic"), "title": r.get("title"),
                                       "topic_only": r["kind"] == "news" and r["date"] > near} for r in todo],
                          "stay": {d: w for d, w in kept.items() if w}}, ensure_ascii=False, indent=1)); return
    if cmd != "apply": sys.exit("unknown command " + cmd)

    new, out = load(a[3]), a[4]; bad = []
    LABEL = {v["kind"]: v["label"] for v in C["days"].values()}
    cats = set()
    for line in (REPO / P["channels_map"]).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|", line)
        if m: cats |= {t.strip() for t in m.group(1).split(",")}
    only = {k: v for k, v in CFG.get("topic_kinds", {}).items() if not k.startswith("_")}
    dates = {r["date"] for r in todo}
    if dates - set(new): bad.append("rows without a new version: " + ", ".join(sorted(dates - set(new))))
    if set(new) - dates: bad.append("rows that must stay as they are: " + ", ".join(sorted(set(new) - dates)))
    used_titles = {u.get("title") for u in plan.get("used", [])}; used_urls = {x for u in plan.get("used", []) for x in u.get("urls", [])}
    rows = []; same = 0
    for r in plan["rows"]:
        d = r["date"]
        if d not in dates or d not in new: rows.append(r); continue
        n = new[d]; kind = n.get("kind") or r["kind"]; topic = n.get("topic", ""); err = []
        if kind not in LABEL: err.append("unknown kind " + kind)
        if topic not in C["topics"] or topic not in cats: err.append(f"topic '{topic}' has no category (CHANNELS.md) – needs Guy")
        if topic in only and kind not in only[topic]: err.append(f"topic '{topic}' does not fit the kind {kind}")
        x = {"date": d, "weekday": r["weekday"], "kind": kind, "label": LABEL.get(kind, ""), "topic": topic, "status": "planned", "title": "", "desc": ""}
        if n.get("title") or not (kind == "news" and d > near):
            src = n.get("sources") or []; ps = n.get("parts") or []
            x.update(status="ready", title=n.get("title", ""), desc=n.get("desc", ""), sources=src, domain=n.get("domain", ""),
                     script={"kind": "draft", "parts": [{"part": p["part"].strip(), "text": p["text"].strip()} for p in ps]})
            err += [f"no {k}" for k in ("title", "desc", "domain") if not x[k].strip()]
            if not src: err.append("no official source")
            for s in src:
                h = urlparse(s.get("url", "")).hostname or ""
                if not s.get("url", "").startswith("https://") or not any(h == k or h.endswith("." + k) for k in HOSTS): err.append("not an official source: " + s.get("url", ""))
            err += problems(prof, ps) + [e for e in retired(x["title"], x["desc"])]
            same += x["title"] == r.get("title")
            if x["title"] in used_titles: err.append("the title was already published")
            if x["title"] != r.get("title") and any(s.get("url") in used_urls for s in src): err.append("a source of a published post")
            if re.search(r"[\w.]+@[\w.]+", json.dumps(x, ensure_ascii=False)): err.append("an email address")
        x["rebuilt"] = today; rows.append(x)
        if err: bad.append(d + ": " + "; ".join(err))
    seen = {}; doms = []
    for r in rows:
        if r["date"] < today or r.get("status") == "cancelled": continue
        for k, v in (("title", r.get("title")), ("opening", pain(parts_of(r)))):
            if v and (k, v) in seen: bad.append(f"{r['date']}: the same {k} as {seen[k, v]}")
            seen[k, v] = r["date"]
        if r["date"] in dates and r.get("domain") and r["domain"] in doms[-3:]: bad.append(f"{r['date']}: the business area '{r['domain']}' was in one of the last 3 posts")
        if r.get("domain"): doms.append(r["domain"])
    if bad: print("NOT WRITTEN – nothing was changed"); print("\n".join(bad)); sys.exit(1)
    mix = {}
    for r in rows:
        if r["date"] > today: mix[r["topic"]] = mix.get(r["topic"], 0) + 1
    save(out, {**plan, "rows": rows})
    print(json.dumps({"rebuilt": len(dates), "of_them_same_subject": same, "stayed": {d: w for d, w in kept.items() if w and d > today}, "topics": mix}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
