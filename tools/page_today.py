"""Keep only today's post on the posts page (profile with publish.page_keeps "today" – Carmel, Guy 22.12.2026).

Usage: python3 tools/page_today.py <posts.json> <plan.json> <files.json> <out posts.json> [--today YYYY-MM-DD]
- posts.json  – with today's new entry already added at the top.
- plan.json   – read back from the plan artifact AFTER it was saved: its "used" list must already hold every entry of posts.json.
- files.json  – the page's file list (list_files): an object with "files", or a list; items are {"path": ...} or plain paths.
Writes the new posts.json (only entries dated today) and prints JSON: {"keep": [...], "remove": [...]}.
"remove" = files of earlier dates under drafts/, posts/, videos/. Files of today or later, index.html, posts.json and tools/ stay.
Exits 1, writes nothing and removes nothing when there is no published post of today, or when an earlier post is not in "used" yet.
"""
import json, re, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict(zip(sys.argv[1:], sys.argv[2:]))
if "--today" in opts: args.remove(opts["--today"])
today = opts.get("--today") or datetime.now(ZoneInfo("Asia/Jerusalem")).date().isoformat()
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
posts, plan, files = load(args[0]), load(args[1]), load(args[2])

def stop(why):
    print("STOP: " + why); sys.exit(1)

now = [p for p in posts if p.get("date") == today]
if not now or not all(p.get("video") and p.get("image") and p.get("text") for p in now):
    stop(f"no complete published post of {today} – the earlier post stays on the page")
used = {u["key"] for u in plan.get("used", []) if not u.get("unpublished")}
missing = [k for p in posts for k in [p.get("id") or p.get("key") or p.get("date")] if k not in used]
if missing: stop("not in the plan's used list yet: " + ", ".join(missing))

paths = [f["path"] if isinstance(f, dict) else f for f in (files["files"] if isinstance(files, dict) else files)]
old = re.compile(r"^(?:drafts|posts|videos)/(?:test-)?(\d{4}-\d{2}-\d{2})(?!\d)[^/]*$")
remove = [p for p in paths if (m := old.match(p)) and m.group(1) < today]
need = {i for p in now for i in [p["image"], *(p.get("images") or [])]}
if need - set(paths): stop("missing on the page: " + ", ".join(sorted(need - set(paths))))
Path(args[3]).write_text(json.dumps(now, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"keep": [p for p in paths if p not in remove], "remove": remove}, ensure_ascii=False, indent=1))
