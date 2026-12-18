# -*- coding: utf-8 -*-
"""Round-trip test: ground-truth index.html -> extract -> content JSON -> build -> index.html, compared byte by byte.

    python3 test_roundtrip.py [--gt ../../m365-copilot-map/index.html] [--media ../../m365-copilot-map]
                              [--content examples/m365-copilot-map.content.json]

The content JSON is re-read from disk (the committed example file), so the test also proves that
the example file is complete. Exit code 0 = byte-identical.
"""
import os, sys, json, argparse, difflib, re, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine, extract, build


def first_diff(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]: return i
    return n if len(a) != len(b) else -1


def main():
    root = os.path.normpath(os.path.join(HERE, "..", ".."))
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default=os.path.join(root, "m365-copilot-map", "index.html"))
    ap.add_argument("--media", default=os.path.join(root, "m365-copilot-map"))
    ap.add_argument("--content", default=os.path.join(HERE, "examples", "m365-copilot-map.content.json"))
    a = ap.parse_args()
    gt = open(a.gt, encoding="utf-8", newline="").read()
    ok = True

    # 1. style.css and app.js are verbatim copies of the inline blocks
    css = open(os.path.join(HERE, "style.css"), encoding="utf-8", newline="").read()
    js = open(os.path.join(HERE, "app.js"), encoding="utf-8", newline="").read()
    print("style.css identical to inline <style>:", css == gt[gt.index("<style>") + 7:gt.index("</style>")])
    print("app.js identical to inline <script>:  ", js == gt[gt.index("<script>") + 8:gt.index("</script>")])
    ok &= css == gt[gt.index("<style>") + 7:gt.index("</style>")] and js == gt[gt.index("<script>") + 8:gt.index("</script>")]

    # 2. extraction is deterministic and matches the committed example
    fresh = extract.extract(gt)
    committed = json.load(open(a.content, encoding="utf-8"))
    stripped = json.loads(json.dumps(committed))
    for m in stripped["modules"]:          # "say" is narration data, not page data
        for t in m.get("tasks", []):
            for s in t["steps"]: s.pop("say", None); s.pop("say_status", None)
    same = json.dumps(fresh, ensure_ascii=False, sort_keys=True) == json.dumps(stripped, ensure_ascii=False, sort_keys=True)
    print("fresh extraction == committed example (ignoring say):", same)
    ok &= same

    # 3. build from the committed content file (through the CLI, media checked and copied)
    with tempfile.TemporaryDirectory() as out:
        r = subprocess.run([sys.executable, os.path.join(HERE, "build.py"), a.content, out, "--media", a.media],
                           capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())
        if r.returncode != 0:
            print("BUILD FAILED"); sys.exit(1)
        mine = open(os.path.join(out, "index.html"), encoding="utf-8", newline="").read()
        copied = sorted(os.path.relpath(os.path.join(dp, f), out) for dp, _, fs in os.walk(out) for f in fs if f != "index.html")
    i = first_diff(gt, mine)
    if i < 0:
        print(f"index.html: BYTE-IDENTICAL ({len(gt.encode('utf-8'))} bytes)")
    else:
        ok = False
        print(f"index.html differs at char {i} (gt {len(gt)} chars, built {len(mine)} chars)")
        print("  gt:   ", gt[max(0, i - 150):i + 150])
        print("  built:", mine[max(0, i - 150):i + 150])
        a_t = re.split(r"(<[^>]+>)", gt); b_t = re.split(r"(<[^>]+>)", mine)
        n = 0
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_t, b_t, autojunk=False).get_opcodes():
            if op != "equal":
                n += 1
                if n <= 15: print(f"  {op}: {''.join(a_t[i1:i2])[:200]!r} -> {''.join(b_t[j1:j2])[:200]!r}")
        print("  diff hunks:", n)

    # 4. media: the build copied exactly the files the page refers to
    used = set(re.findall(r'(?:src|poster|data-a)="((?:img|aud|fig|vid|fonts)/[^"]+)"', gt)) | set(re.findall(r'url\((fonts/[^)]+)\)', gt))
    print(f"media referenced by ground truth: {len(used)}; copied by build: {len(copied)}; same set: {set(copied) == used}")
    ok &= set(copied) == used
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
