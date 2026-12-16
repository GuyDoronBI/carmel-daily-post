"""Which publish switches are open today (Israel date). Usage: python3 tools/switches.py <profile> [YYYY-MM-DD]
Carmel is open when carmel_switches.publish is true, or when today >= carmel_switches.publish_from (Guy, 15.12.2026)."""
import json, sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

p = json.loads((Path(__file__).resolve().parent.parent / "profiles" / sys.argv[1] / "profile.json").read_text(encoding="utf-8"))
today = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else datetime.now(ZoneInfo("Asia/Jerusalem")).date()
c, g = p.get("carmel_switches") or {}, p.get("guy_switches")
start = c.get("publish_from")
carmel = c.get("publish") is True or bool(start and today >= date.fromisoformat(start))
print(json.dumps({"date": today.isoformat(), "carmel_publish": "OPEN" if carmel else "CLOSED",
                  "carmel_email": "OPEN" if c.get("email") is True else "CLOSED",
                  "guy_publish": "by target 'enabled'" if g is None else "OPEN" if g.get("publish") is True else "CLOSED"}))
