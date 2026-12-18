# -*- coding: utf-8 -*-
"""Read a built guide (index.html) and write the content file (JSON) that rebuilds it.

    python3 extract.py <index.html> <out.content.json> [--say narration_say.json]

Inline text is turned back into the content markup (**ui**, `code`, Latin runs without <bdi>);
every value is checked by rendering it again, and a value the markup cannot express is kept
verbatim as {"html": "..."}.  Frame geometry is recovered in image pixels.
"""
import re, sys, json, argparse
import engine
from engine import T, plain, esc, attr, pct_box, cv_geom, overview, fmt

VOID = {"img", "input", "meta", "br", "link", "source", "hr", "wbr", "path"}
TAG = re.compile(r"""<(?:[^>"']|"[^"]*"|'[^']*')*>""")


class Node:
    __slots__ = ("tag", "start", "children", "end", "attrs")

    def __init__(self, tag, start):
        self.tag = tag; self.start = start; self.children = []; self.end = ""
        self.attrs = dict((k.lower(), v if v is not None else (v2 if v2 is not None else ""))
                          for k, v, v2 in re.findall(r'([\w:-]+)(?:="([^"]*)"|=([^\s>"]+))?', start[len(tag) + 1:]))

    @property
    def cls(self): return self.attrs.get("class", "")

    def inner(self): return "".join(c if isinstance(c, str) else c.raw() for c in self.children)

    def raw(self): return self.start + self.inner() + self.end

    def els(self): return [c for c in self.children if not isinstance(c, str)]

    def find(self, pred):
        for c in self.els():
            if pred(c): return c
            r = c.find(pred)
            if r is not None: return r
        return None

    def findall(self, pred, out=None):
        out = [] if out is None else out
        for c in self.els():
            if pred(c): out.append(c)
            c.findall(pred, out)
        return out

    def by_cls(self, cls):
        return self.find(lambda n: cls in n.cls.split())

    def text(self): return re.sub(r"<[^>]+>", "", self.inner())


def parse(html):
    root = Node("#root", "<#root>"); stack = [root]; pos = 0
    while True:
        m = TAG.search(html, pos)
        if not m: break
        if m.start() > pos: stack[-1].children.append(html[pos:m.start()])
        tok = m.group(); pos = m.end()
        if tok.startswith("</"):
            name = tok[2:-1].strip().lower()
            while stack[-1].tag != name:
                if len(stack) == 1: raise ValueError("stray " + tok)
                stack.pop()  # tolerate unclosed
            stack[-1].end = tok; stack.pop()
        elif tok.startswith("<!"):
            stack[-1].children.append(tok)
        else:
            name = re.match(r"<([\w-]+)", tok).group(1).lower()
            n = Node(name, tok); stack[-1].children.append(n)
            if name not in VOID and not tok.endswith("/>"):
                if name in ("script", "style"):
                    end = html.index("</" + name + ">", pos)
                    n.children.append(html[pos:end]); n.end = "</" + name + ">"; pos = end + len(n.end)
                else:
                    stack.append(n)
    if pos < len(html): stack[-1].children.append(html[pos:])
    return root


# ---------------------------------------------------------------- inline text inversion
STATS = {"text": 0, "verbatim": 0}
VERBATIM = []


def U(h, where=""):
    """inverse of engine.T: the content string whose rendering is exactly h"""
    s = h.replace("<bdi>", "").replace("</bdi>", "")
    s = re.sub(r'<code dir="ltr">(.*?)</code>', lambda m: "`" + m.group(1) + "`", s)
    s = re.sub(r'<b class="ui(?: nw)?">(.*?)</b>', lambda m: "**" + m.group(1) + "**", s)
    STATS["text"] += 1
    if T(s) == h:
        return s
    STATS["verbatim"] += 1; VERBATIM.append((where, h))
    return {"html": h}


def ui_of(n):
    return U(n.inner(), n.cls or n.tag)


def check(rendered, original, what):
    if rendered != original:
        i = next((k for k in range(min(len(rendered), len(original))) if rendered[k] != original[k]), min(len(rendered), len(original)))
        raise AssertionError(f"{what}: re-render differs at {i}\n  orig: {original[max(0, i - 120):i + 160]}\n  mine: {rendered[max(0, i - 120):i + 160]}")


# ---------------------------------------------------------------- geometry inversion
def box_px(style, iw, ih):
    l, t, w, h = map(float, re.match(r"left:([\d.-]+)%;top:([\d.-]+)%;width:([\d.-]+)%;height:([\d.-]+)%", style).groups())
    b = [l * iw / 100, t * ih / 100, (l + w) * iw / 100, (t + h) * ih / 100]
    r = [round(x) for x in b]
    if pct_box(r, iw, ih) == style:
        return r
    for nd in (1, 2, 3, 4):
        r = [round(x, nd) for x in b]
        if pct_box(r, iw, ih) == style:
            return r
    raise ValueError("box not recoverable: " + style)


def view_px(style, iw):
    W, L, Tp = map(float, re.match(r"width:([\d.-]+)%;left:([\d.-]+)%;top:([\d.-]+)%", style).groups())
    fw = iw / W * 100; fx0 = -L * fw / 100; fy0 = -Tp * (fw / engine.A) / 100
    want = style

    def ok(v):
        g = cv_geom(v, iw)
        return f"width:{fmt(g[0])}%;left:{fmt(g[1])}%;top:{fmt(g[2])}%" == want
    for nd in (0, 1, 2, 3, 4, 5, 6):
        v = [round(fx0, nd), round(fy0, nd), round(fw, nd)]
        vi = [int(x) if float(x).is_integer() and x != 0 else x for x in v]   # keep 0.0 / -0.0: the sign shows as "-0.000"
        if ok(vi): return vi
        for z in (0.0, -0.0):
            vz = [z if x == 0 else x for x in vi]
            if ok(vz): return vz
        vz = [int(x) if x == 0 else x for x in vi]
        if ok(vz): return vz
    # fw may need a finer search (width is printed with 3 decimals only)
    raise ValueError("view not recoverable: " + style)


# ---------------------------------------------------------------- blocks
def note_of(n):
    kind = n.cls.split()[1][2:]
    body = n.els()[1]
    lab = body.els()[0]
    rest = body.inner()[len(lab.raw()) + 1:]
    return {"type": "note", "kind": kind, "text": U(rest, "note")}


def table_of(n):
    tb = n.find(lambda x: x.tag == "table")
    head = [U(th.inner(), "th") for th in tb.findall(lambda x: x.tag == "th")]
    rows = []
    for tr in tb.find(lambda x: x.tag == "tbody").els():
        rows.append([U(td.inner(), "td") for td in tr.els()])
    b = {"type": "table", "head": head, "rows": rows}
    if tb.attrs.get("class"): b["cls"] = tb.attrs["class"]
    return b


def hotmap_of(n):
    img = n.find(lambda x: x.tag == "img")
    iw, ih = int(img.attrs["width"]), int(img.attrs["height"])
    btns = n.findall(lambda x: x.tag == "button" and x.cls == "hs")
    items = n.findall(lambda x: x.cls == "hm-i")
    spots = []
    for b, it in zip(btns, items):
        d = it.els()[1]
        title = d.els()[0]; p = d.els()[1]
        txt = p.inner(); link = None
        mm = re.search(r' <a href="#([\w-]+)">' + re.escape(engine.UI["to_module"]) + "</a>$", txt)
        if mm:
            link = mm.group(1); txt = txt[:mm.start()]
        s = {"box": box_px(b.attrs["style"], iw, ih), "title": U(title.inner(), "hm title"), "text": U(txt, "hm text")}
        if link: s["link"] = link
        spots.append(s)
    return {"type": "hotmap", "img": img.attrs["src"][4:], "alt": img.attrs["alt"], "spots": spots}


def examples_of(n):
    out = []
    for ex in n.findall(lambda x: x.cls == "ex"):
        t = ex.by_cls("ex-t"); cp = ex.by_cls("cp"); p = ex.by_cls("ex-p"); w = ex.by_cls("ex-w")
        e = {"title": U(t.inner(), "ex-t"), "prompt": U(p.inner(), "ex-p")}
        copy = cp.attrs["data-copy"]
        import html as H
        if esc(plain(e["prompt"])) != copy:
            e["copy"] = H.unescape(copy)
        if w: e["why"] = U(w.inner(), "ex-w")
        out.append(e)
    return out


_G = None


def renderer():
    global _G
    if _G is None:
        _G = engine.Guide({"modules": []}, lambda n: (0, 0))
    return _G


def node_of(d):
    tone = [c[3:] for c in d.cls.split() if c.startswith("nd-")]
    e = d.els(); n = {}
    if e[0].tag == "span" and e[0].cls == "n":
        n["num"] = int(e[0].text()); e = e[1:]
    n["title"] = U(e[0].inner(), "node"); n["sub"] = U(e[1].inner(), "node sub")
    if tone: n["tone"] = tone[0]
    return n


def diagram_of(body):
    """structured form of a figure body; None when it is not one of the known diagram kinds"""
    if body.cls == "anat":
        s, c = body.els()
        parts = []
        for sp, pc in zip(s.els(), c.els()):
            parts.append({"key": sp.cls.split()[1][3:], "text": sp.inner(), "title": pc.els()[0].inner(), "desc": pc.els()[1].inner()})
        return {"kind": "anatomy", "parts": parts}
    if body.cls != "dgm":
        return None
    d = {"aria": body.attrs["aria-label"]}
    first = body.els()[0]
    if first.cls == "hub4":
        e = first.els()
        d.update(kind="hub", center=node_of(e[0].els()[0]), spokes=[node_of(x.els()[0]) for x in e[1:]])
        return {"kind": d.pop("kind"), **d}
    rows = []; loop = None
    for r in body.els():
        if r.cls == "fl-loop":
            loop = U(r.els()[1].inner(), "loop"); continue
        items = []
        for it in r.els():
            if it.cls.startswith("arr"):
                a = {}
                tone = [c[4:] for c in it.cls.split() if c.startswith("arr-") and c != "arr-l"]
                if tone: a["tone"] = tone[0]
                em = it.find(lambda x: x.tag == "em")
                if em: a["label"] = U(em.inner(), "arrow")
                items.append({"arrow": a})
            elif it.cls == "fl-col":
                col = {}
                ns = it.els()
                if ns and ns[0].cls == "fl-note":
                    col["note"] = U(ns[0].inner(), "fl-note"); ns = ns[1:]
                col["nodes"] = [node_of(x) for x in ns]
                items.append({"col": col})
            else:
                items.append(node_of(it))
        row = {"items": items}
        if "fl-eq" in r.cls.split(): row = {"eq": True, **row}
        rows.append(row)
    out = {"kind": "flow", "aria": d["aria"], "rows": rows}
    if loop is not None: out["loop"] = loop
    return out


def decision_of(n):
    h, *rows = n.els()
    out = {"type": "decision", "head": [U(x.inner()) for x in h.els()], "rows": []}
    for r in rows:
        e = r.els()
        need = U(e[0].els()[0].inner(), "dec need")
        if "dec-split" in r.cls.split():
            split = []
            for sub in e[1].els():
                se = sub.els()
                split.append({"when": U(se[0].inner()), "tool": U(se[2].inner()), "module": se[2].attrs["href"][1:]})
            out["rows"].append({"need": need, "split": split})
        else:
            out["rows"].append({"need": need, "tool": U(e[2].inner()), "module": e[2].attrs["href"][1:]})
    return out


def verified(b, n):
    """keep a structured block only if it renders back to exactly the original markup"""
    try:
        if renderer().block(b) == n.raw():
            return b
    except Exception:
        pass
    return {"type": "html", "html": n.raw()}


def block_of(n, size):
    if isinstance(n, str):
        raise ValueError("loose text in block list: " + n[:80])
    c = n.cls
    if n.tag == "p" and not n.attrs: return {"type": "p", "text": U(n.inner(), "p")}
    if n.tag == "ul" and not n.attrs: return {"type": "ul", "items": [U(li.inner(), "li") for li in n.els()]}
    if c.startswith("note "): return note_of(n)
    if c == "tbl": return table_of(n)
    if n.tag == "figure" and c == "dg":
        cap = n.els()[-1]
        caption = U(cap.inner(), "figcaption")
        body = n.els()[0] if len(n.children) == 2 else None
        d = diagram_of(body) if body is not None else None
        if d:
            b = verified({"type": "fig", "diagram": d, "caption": caption}, n)
            if b["type"] == "fig": return b
        return {"type": "fig", "html": "".join(x if isinstance(x, str) else x.raw() for x in n.children[:-1]), "caption": caption}
    if c == "dec": return verified(decision_of(n), n)
    if c == "legend":
        return verified({"type": "legend", "items": [U(lg.els()[1].inner(), "legend") for lg in n.els()]}, n)
    if n.tag == "a" and c == "open-help":
        b = {"type": "helplink", "text": U(n.inner(), "open-help")}
        if n.attrs["href"] != "#how-demo": b["href"] = n.attrs["href"][1:]
        return verified(b, n)
    if c == "hm": return hotmap_of(n)
    if c == "exs": return {"type": "examples", "items": examples_of(n)}
    return {"type": "html", "html": n.raw()}


def blocks_of(n):
    return [block_of(x, None) for x in n.children]


# ---------------------------------------------------------------- pages
def vid_of(fig):
    lab = fig.by_cls("vl-t"); ln = lab.by_cls("vl-len")
    label_html = lab.inner()[:-(len(ln.raw()) + 1)]
    v = fig.find(lambda x: x.tag == "video")
    return {"label": U(label_html, "video label"), "length": ln.text()[1:-1], "src": v.attrs["src"], "poster": v.attrs["poster"],
            "aria": v.attrs["aria-label"]}


def icon_of(span):
    img = span.find(lambda x: x.tag == "img")
    return {"kind": "app" if "appico" in span.cls.split() else "fx", "src": img.attrs["src"]}


def colors(style):
    m = re.match(r"--mc:([^;]+);--mcd:([^;\"]+)", style)
    return m.group(1), m.group(2)


def extract(html, say=None):
    root = parse(html)
    out = {"schema": 1}
    title_el = root.find(lambda x: x.tag == "title")
    top_t = root.by_cls("top-t")
    out["title"] = U(top_t.inner(), "title")
    assert plain(out["title"]) == title_el.text()
    out["lang"] = root.find(lambda x: x.tag == "html").attrs["lang"]
    brand = root.by_cls("brand"); logo = brand.find(lambda x: x.tag == "img")
    out["brand"] = {"name": brand.attrs["aria-label"], "url": brand.attrs["href"], "logo": logo.attrs["src"]}
    js = root.find(lambda x: x.tag == "script").inner()
    m = re.search(r'localStorage\.getItem\("([\w-]+)done"\)', js)
    if m and m.group(1) != engine.JS_STORE: out["storage_prefix"] = m.group(1)

    foot = root.by_cls("foot"); fe = foot.els()
    tel = fe[4]
    out["footer"] = {"by": fe[1].inner(), "site_text": fe[2].inner(), "whatsapp_url": fe[3].attrs["href"],
                     "whatsapp_text": fe[3].inner()[len(fe[3].els()[0].raw()):], "phone_url": tel.attrs["href"],
                     "phone_label": tel.inner()[:tel.inner().index("<bdi")], "phone": tel.els()[0].inner(), "copyright": fe[5].inner()}

    # ---- modules first (other pages refer to them)
    mods = []
    secs = {s.attrs["id"]: s for s in root.findall(lambda x: x.tag == "section")}
    mod_secs = [s for s in secs.values() if s.cls == "page mod"]
    for s in mod_secs:
        mid = s.attrs["id"]
        mc, mcd = colors(s.attrs["style"])
        hdr = s.by_cls("mh")
        mod = {"id": mid, "title": U(hdr.find(lambda x: x.tag == "h1").inner(), "mod title"),
               "goal": U(s.by_cls("goal").inner(), "goal"), "color": mc, "color_dark": mcd,
               "icon": icon_of(hdr.els()[0])}
        mv = s.by_cls("modvid")
        if mv:
            v = vid_of(mv); vv = {"src": v["src"], "poster": v["poster"], "length": v["length"]}
            num = int(hdr.by_cls("mnum").text())
            if v["label"] != engine.UI["mod_video_label"].format(num=num): vv["label"] = v["label"]
            if v["aria"] != engine.UI["mod_video_aria"].format(title=plain(mod["title"])): vv["aria"] = v["aria"]
            mod["video"] = vv
        # tasks
        tasks = []; group = None
        tc = s.find(lambda x: x.cls.startswith("tcards"))
        if tc:
            for el in tc.els():
                if el.tag == "h3":
                    group = U(el.inner(), "tgrp"); continue
                tid = el.attrs["data-tid"]
                t = task_of(secs[tid], mid)
                if group: t = {"group": group, **t}; group = None
                assert U(el.by_cls("tc-w").inner()) == t.get("when"), tid
                tasks.append(t)
            ncols = tc.cls.split()[1]
            auto = "c3" if len(tasks) == 3 and not any(t.get("group") for t in tasks) else "c2"
            if ncols != auto: mod["cols"] = ncols
        if tasks: mod["tasks"] = tasks
        mod["brief"] = [U(li.inner(), "brief") for li in s.by_cls("brief").els()]
        xsl = s.by_cls("xsl")
        if xsl:
            mod["topics"] = [{"title": U(d.by_cls("xs-t").inner(), "xs-t"), "blocks": blocks_of(d.by_cls("xs-b"))} for d in xsl.els()]
        mods.append(mod)
    out["modules"] = mods
    byid = {m["id"]: m for m in mods}

    # ---- side groups
    side = root.by_cls("side")
    out["groups"] = [{"title": U(g.by_cls("grp").inner(), "grp"), "modules": [a.attrs["href"][1:] for a in g.els() if a.tag == "a"]}
                     for g in side.findall(lambda x: x.cls == "sg")]

    # ---- module cards: short line, count line
    for a in secs["modules"].findall(lambda x: x.cls == "mc"):
        m = byid[a.attrs["href"][1:]]
        m["short"] = U(a.by_cls("mc-l").inner(), "mc-l")
        cnt = a.by_cls("mc-c").inner()
        m["_count"] = cnt

    # ---- home
    home = secs["home"]
    h = {"purpose": U(home.by_cls("purpose").inner(), "purpose"), "updated": U(home.by_cls("upd").inner(), "upd")}
    hv = home.by_cls("hvids")
    if hv:
        h["videos"] = []
        for f in hv.els():
            v = vid_of(f)
            if v["aria"] == plain(v["label"]): del v["aria"]
            h["videos"].append(v)
    h["lead"] = U(home.by_cls("lead").inner(), "lead")
    h["doors"] = []
    for d in home.findall(lambda x: x.cls == "door"):
        mc, mcd = colors(d.attrs["style"])
        e = d.els()
        h["doors"].append({"page": d.attrs["href"][1:], "title": U(e[1].inner()), "text": U(e[2].inner()), "icon": icon_of(e[0]),
                           "color": mc, "color_dark": mcd})
    h["howlink"] = U(home.by_cls("howlink").els()[0].inner(), "howlink")
    out["home"] = h

    # ---- path
    ps = secs["path"]
    p = {"h1": U(ps.find(lambda x: x.tag == "h1").inner()), "lead": U(ps.by_cls("lead").inner()), "route": []}
    for li in ps.by_cls("route").els():
        a = li.els()[0]
        if "rt-more" in a.cls:
            b = a.by_cls("rt-b").els()
            p["more"] = {"href": a.attrs["href"][1:], "title": U(b[0].inner()), "text": U(b[1].inner())}
            continue
        mid = a.attrs["href"][1:]; txt = U(a.by_cls("rt-b").els()[1].inner())
        r = {"module": mid}
        if txt != byid[mid]["short"]: r["text"] = txt
        if "rt-1" in a.cls:
            p["start"] = a.by_cls("rt-go").els()[0].inner()
        p["route"].append(r)
    out["path"] = p

    # ---- find
    fs = secs["find"]
    out["find"] = {"h1": U(fs.find(lambda x: x.tag == "h1").inner()), "lead": U(fs.by_cls("lead").inner()),
                   "placeholder": fs.by_cls("fq").attrs["placeholder"]}
    import html as Hh
    for a in fs.findall(lambda x: x.cls == "fx"):
        mid = a.attrs["data-m"]; tid = a.attrs["href"][1:]
        m = byid[mid]; t = next(t for t in m["tasks"] if mid + "-" + t["id"] == tid)
        key = Hh.unescape(a.attrs["data-k"])
        if key != engine.Guide.find_key(None, m, t):
            t["keys"] = key

    # ---- modules page
    ms = secs["modules"]
    out["modules_page"] = {"h1": U(ms.find(lambda x: x.tag == "h1").inner()), "lead": U(ms.by_cls("lead").inner())}

    # ---- how
    hs = secs["how"]
    how = {"h1": U(hs.find(lambda x: x.tag == "h1").inner()), "lead": U(hs.by_cls("lead").inner())}
    hvf = hs.by_cls("howvid")
    if hvf:
        v = vid_of(hvf)
        if v["aria"] == plain(v["label"]): del v["aria"]
        how["video"] = v
    how["steps"] = [{"title": U(li.by_cls("rt-b").els()[0].inner()), "text": U(li.by_cls("rt-b").els()[1].inner())} for li in hs.by_cls("steps3").els()]
    how["demo_h2"] = U(hs.find(lambda x: x.tag == "h2").inner())
    how["sublead"] = U(hs.by_cls("sublead").inner())
    pm = hs.by_cls("pmock")
    fr = pm.by_cls("frame"); cv = fr.by_cls("cv"); img = cv.find(lambda x: x.tag == "img")
    iw, ih = int(img.attrs["width"]), int(img.attrs["height"])
    mk = {"img": img.attrs["src"][4:], "target": box_px(cv.by_cls("hl").attrs["style"], iw, ih), "view": view_px(cv.attrs["style"], iw),
          "text": U(pm.by_cls("pm-cap").by_cls("t").inner(), "mock text"),
          "current": len(pm.by_cls("pm-pills").els()) and [i for i, e in enumerate(pm.by_cls("pm-pills").els(), 1) if e.cls == "on"][0],
          "total": len(pm.by_cls("pm-pills").els())}
    how["mock"] = mk
    how["items"] = [U(li.els()[1].inner(), "use-l") for li in hs.by_cls("use-l").els()]
    out["how"] = how

    # ---- count lines that the default wording does not produce
    g = engine.Guide({"modules": mods, "ui": {}}, lambda n: (0, 0))
    for m in mods:
        cnt = m.pop("_count")
        if g.count_line(m) != cnt: m["count"] = cnt

    # ---- narration text (not in the page: comes from a separate SAY dict)
    if say:
        import narration
        print("say lines: matched {matched}, missing {missing}, to check {check}".format(**narration.merge_say(out, say)))
    return out


def dumps(c):
    """JSON with one item per line, but short number lists (boxes, views) kept on one line"""
    s = json.dumps(c, ensure_ascii=False, indent=1)
    return re.sub(r"\[\s*(-?[\d.]+(?:,\s*-?[\d.]+)*)\s*\]", lambda m: "[" + re.sub(r",\s*", ", ", m.group(1)) + "]", s) + "\n"


def plain_src(t):
    return plain(t) if isinstance(t, dict) else re.sub(r"<[^>]+>", "", t.replace("`", ""))


def task_of(sec, mid):
    tid = sec.attrs["id"]
    assert tid.startswith(mid + "-")
    t = {"id": tid[len(mid) + 1:], "title": U(sec.find(lambda x: x.tag == "h1").inner(), "task h1")}
    st = sec.by_cls("start")
    if st: t["start"] = U(st.inner(), "start")
    player = sec.by_cls("player")
    voice = "data-voice" in player.attrs
    auds = [i.attrs["data-a"] for i in player.els() if i.tag == "i"]
    steps = []
    for k, fr in enumerate(sec.findall(lambda x: x.cls == "fr"), 1):
        cap = fr.by_cls("t"); sm = cap.find(lambda x: x.tag == "small")
        txt = cap.inner(); det = None
        if sm and txt.endswith(sm.raw()):
            txt = txt[:-len(sm.raw())]; det = U(sm.inner(), "small")
        s = {"text": U(txt, "fcap")}
        if det is not None: s["detail"] = det
        cv = fr.by_cls("cv"); img = cv.find(lambda x: x.tag == "img")
        iw, ih = int(img.attrs["width"]), int(img.attrs["height"])
        s["img"] = img.attrs["src"][4:]
        hl = cv.by_cls("hl"); ar = cv.by_cls("area")
        if hl: s["target"] = box_px(hl.attrs["style"], iw, ih)
        if ar: s["area"] = box_px(ar.attrs["style"], iw, ih)
        s["view"] = view_px(cv.attrs["style"], iw)
        if voice and auds[k - 1] != f"aud/{tid}-{k}.mp3": s["audio"] = auds[k - 1]
        steps.append(s)
    t["steps"] = steps
    if not voice: t["voice"] = False
    t["result"] = U(sec.by_cls("done-box").els()[0].inner()[len('<b>' + engine.UI["result"] + '</b> '):], "result")
    for pn in sec.findall(lambda x: x.cls == "panel"):
        c = pn.attrs["id"][len(tid) + 1:]
        if c == "w":
            t["when"] = U(pn.els()[0].inner(), "when")
        elif c == "n":
            t["notes"] = blocks_of(pn)
        elif c == "e":
            t["examples"] = examples_of(pn)
        elif c == "t":
            t["trouble"] = [[U(li.els()[0].inner(), "trb a"), U(li.inner()[len(li.els()[0].raw()) + 1:], "trb b")] for li in pn.els()[0].els()]
        elif c == "a":
            for s, li in zip(steps, pn.els()[0].els()):
                a = U(li.inner(), "all")
                auto = None
                if isinstance(s["text"], str) and isinstance(s.get("detail", ""), str):
                    auto = s["text"] + (" " + s["detail"] if s.get("detail") else "")
                if a != auto: s["all"] = a
    # key order: when right after title
    order = ["id", "title", "when", "start", "steps", "result", "notes", "examples", "trouble", "voice"]
    return {k: t[k] for k in order if k in t}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html"); ap.add_argument("out"); ap.add_argument("--say", help="SAY dict {step-key: say text}: a .py file with SAY = {...}, or .json")
    a = ap.parse_args()
    html = open(a.html, encoding="utf-8").read()
    say = None
    if a.say:
        import narration
        say = narration.load_say(a.say)
    c = extract(html, say)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(dumps(c))
    print(f"modules {len(c['modules'])}, tasks {sum(len(m.get('tasks', [])) for m in c['modules'])}, "
          f"texts {STATS['text']}, verbatim {STATS['verbatim']}")
    for w, h in VERBATIM: print("  verbatim", w, ":", h[:120])


if __name__ == "__main__":
    main()
