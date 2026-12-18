# -*- coding: utf-8 -*-
"""Build an interactive guide from a content file.

    python3 build.py <content.json> <out_dir> --media <dir with img/ aud/ fig/ fonts/ vid/>
                     [--css style.css] [--js app.js] [--no-copy] [--allow-missing]

Writes <out_dir>/index.html and copies only the media files the page references
(the fonts named in style.css included). Stops with a list if any referenced file is missing.
"""
import os, re, sys, json, shutil, argparse
import engine

HERE = os.path.dirname(os.path.abspath(__file__))


def image_size_from(media):
    cache = {}

    def size(name):
        if name not in cache:
            from PIL import Image
            p = os.path.join(media, "img", name)
            with Image.open(p) as im:
                cache[name] = im.size
        return cache[name]
    return size


def check_refs(content):
    """links between parts of the content (module ids in groups, path, decision tables, doors) must resolve"""
    ids = [m["id"] for m in content["modules"]]
    pages = set(ids) | {"home", "path", "find", "modules", "how"}
    bad = [f"duplicate module id {i!r}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for g in content.get("groups", []):
        bad += [f"groups[{g['title']!r}] -> {i!r}" for i in g["modules"] if i not in ids]
    grouped = {i for g in content.get("groups", []) for i in g["modules"]}
    bad += [f"module {i!r} is in no group (it would be missing from the side menu)" for i in ids if i not in grouped]
    bad += [f"path.route -> {r['module']!r}" for r in content.get("path", {}).get("route", []) if r["module"] not in ids]
    mo = content.get("path", {}).get("more")
    if mo and mo["href"] not in pages: bad.append(f"path.more.href -> {mo['href']!r}")
    bad += [f"home.doors -> {d['page']!r}" for d in content.get("home", {}).get("doors", []) if d["page"] not in pages]
    def walk(x, where):
        if isinstance(x, dict):
            if x.get("type") == "decision":
                def mods(y):
                    if isinstance(y, dict):
                        if "module" in y: yield y["module"]
                        for v in y.values(): yield from mods(v)
                    elif isinstance(y, list):
                        for v in y: yield from mods(v)
                bad.extend(f"{where}: decision -> {i!r}" for i in mods(x.get("rows", [])) if i not in ids)
            for k, v in x.items(): walk(v, where)
        elif isinstance(x, list):
            for v in x: walk(v, where)
    for m in content["modules"]: walk(m, f"module {m['id']!r}")
    if bad:
        raise SystemExit("broken references in the content file:\n  " + "\n  ".join(bad))


def render(content, media, css=None, js=None, sizes=None):
    """returns (html, set of media paths referenced)"""
    check_refs(content)
    css = css if css is not None else open(os.path.join(HERE, "style.css"), encoding="utf-8").read()
    js = js if js is not None else open(os.path.join(HERE, "app.js"), encoding="utf-8").read()
    size = sizes or image_size_from(media)
    if not sizes:
        missing = sorted({s["img"] for m in content["modules"] for t in m.get("tasks", []) for s in t["steps"]
                          if not os.path.exists(os.path.join(media, "img", s["img"]))})
        if missing:
            raise SystemExit("missing images (needed for their size):\n  " + "\n  ".join("img/" + x for x in missing))
    g = engine.Guide(json.loads(json.dumps(content)), size)
    html = g.html(css, engine.adapt_js(js, content))
    refs = set(g.media)
    refs |= set(re.findall(r'url\((fonts/[^)]+)\)', css))
    refs |= set(re.findall(r'(?:src|poster|data-a)="((?:img|aud|fig|vid|fonts)/[^"]+)"', html))
    return html, refs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("content"); ap.add_argument("out")
    ap.add_argument("--media", required=True, help="folder that holds img/ aud/ fig/ fonts/ vid/")
    ap.add_argument("--css"); ap.add_argument("--js")
    ap.add_argument("--no-copy", action="store_true", help="write index.html only")
    ap.add_argument("--allow-missing", action="store_true", help="warn instead of failing on missing media")
    a = ap.parse_args()
    content = json.load(open(a.content, encoding="utf-8"))
    css = open(a.css, encoding="utf-8").read() if a.css else None
    js = open(a.js, encoding="utf-8").read() if a.js else None
    html, refs = render(content, a.media, css, js)
    missing = sorted(r for r in refs if not os.path.exists(os.path.join(a.media, r)))
    if missing and not a.allow_missing:
        sys.exit("missing media files:\n  " + "\n  ".join(missing))
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8", newline="") as f:
        f.write(html)
    copied = 0
    if not a.no_copy:
        for r in sorted(refs):
            src = os.path.join(a.media, r); dst = os.path.join(a.out, r)
            if not os.path.exists(src) or os.path.abspath(src) == os.path.abspath(dst):
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst); copied += 1
    ntasks = sum(len(m.get("tasks", [])) for m in content["modules"])
    print(f"wrote {os.path.join(a.out, 'index.html')} ({len(html.encode('utf-8')) // 1024} KB): "
          f"{len(content['modules'])} modules, {ntasks} tasks, {len(refs)} media referenced, {copied} copied"
          + (f", {len(missing)} MISSING" if missing else ""))
    for x in missing: print("  missing:", x)


if __name__ == "__main__":
    main()
