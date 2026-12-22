"""Is the line that opens the pain part of today's post new? (Tzafnat 15.12, Guy 16.12.2026)
Usage: python3 tools/check_opening.py <text file> <posts.json or plan.json> [draft.json ...]
A plan.json with a "used" list (tools/plan_carmel.py, Guy 22.12.2026) is the memory of the openings already used; several
files may be given, in any order.
Prints OK and exits 0, or names the repeated line and exits 1."""
import json, re, sys

BANNED = re.compile(r"מכירים\s+את\s+(זה|המצב|הסיטואציה|התחושה)")
norm = lambda s: re.sub(r"[^\w\s]", "", s).strip()

def opening(text):
    """First sentence of the second non-empty line (the first line is the headline)."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return norm(re.split(r"(?<=[?!.:])\s", lines[1])[0]) if len(lines) > 1 else ""

def main():
    text = open(sys.argv[1], encoding="utf-8").read()
    today = opening(text)
    if not today:
        sys.exit("FAIL: the text has no second line")
    if BANNED.search(text):
        print("FAIL: 'מכירים את זה' is not allowed – write a new line from today's topic"); sys.exit(1)
    for path in sys.argv[2:]:
        data = json.load(open(path, encoding="utf-8"))
        for u in data.get("used", []) if isinstance(data, dict) else []:
            if u.get("opening") == today:
                print(f"FAIL: already used on {u.get('date')}: {today}"); sys.exit(1)
        for post in data if isinstance(data, list) else [data]:
            if post.get("text") and post["text"].strip() != text.strip() and opening(post["text"]) == today:
                print(f"FAIL: already used on {post.get('date')}: {today}"); sys.exit(1)
    print("OK:", today)

if __name__ == "__main__":
    main()
