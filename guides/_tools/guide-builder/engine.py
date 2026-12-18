# -*- coding: utf-8 -*-
"""Rendering engine for the interactive Hebrew (RTL) software guide.

Everything guide-specific comes from the content dict (see NOTES.md for the schema).
The Hebrew interface labels of the guide template live in UI below; a content file
may override any of them under "ui".
"""
import json
import re, html as H

A = 1.6  # frame aspect ratio (width / height) of every walkthrough frame
PTR = '<svg viewBox="0 0 24 24"><path d="M5 2l14 11-6.2 1.1 3.6 7.1-3 1.5-3.6-7.2L5 19.6z"/></svg>'
WA_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 '
          '18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 '
          '1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.4.1-.7.3-.2.3-.9.9-.9 '
          '2.2s.9 2.5 1 2.7c.1.2 1.8 2.8 4.4 3.9 1.6.7 2.3.8 3.1.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z"/></svg>')

# ---------------------------------------------------------------- template labels (Hebrew guide template)
UI = {
    "home_btn": "דף הבית", "menu_btn": "מודולים", "menu_aria": "תפריט המודולים", "side_aria": "מודולים",
    "lb_aria": "תצוגה מוגדלת", "lb_close": "סגירה",
    "module": "מודול", "module_of": "מודול {num}: {title}",
    "print": "הדפסת המודול", "print_title": "הדפסת המודול וכל ההדגמות שלו כחוברת",
    "mod_video_label": "סרטון פתיחה: מה יש במודול {num}", "mod_video_aria": "סרטון פתיחה: {title}",
    "lead_tasks": "בחרו משימה כדי לראות הדגמה צעד אחר צעד.", "lead_topics": "פתחו נושא כדי לקרוא עליו.",
    "more_in_module": "עוד במודול", "xs_open": "פתיחה", "xs_close": "סגירה",
    "done_aria": "הושלם", "open_demo": "פתיחת ההדגמה",
    "mprog": "מתוך {n} משימות",
    "pn_aria": "מעבר בין מודולים", "pn_home_prev": "→ דף הבית", "pn_home_next": "דף הבית ←",
    "step": "שלב {n}", "replay_title": "הצגה חוזרת של השלב", "replay": "שוב", "full_title": "המסך המלא בגדול",
    "full": "הגדלה", "help_title": "הסבר על מסך ההדגמה", "help": "עזרה", "prev": "→ הקודם", "next": "הבא ←",
    "result": "✓ התוצאה:", "next_task": "המשימה הבאה: {title} ←", "next_task_mod": "המשימה הבאה, במודול {num}: {title} ←",
    "back_home": "חזרה לדף הבית ←", "more": "עוד על המשימה:",
    "tab_w": "מתי משתמשים", "tab_n": "הערות", "tab_e": "הנחיות לדוגמה", "tab_t": "כשמשהו לא עובד", "tab_a": "כל השלבים",
    "copy": "העתקה", "note_info": "הערה", "note_warn": "אזהרה", "note_rec": "המלצה",
    "find_input_aria": "חיפוש משימה", "find_chips_aria": "סינון לפי מודול",
    "to_module": "למודול ←", "resume": "→ חזרה להדגמה",
    "mock_pills": ["↻ שוב", "⤢ הגדלה", "? עזרה"], "mock_more": "עוד על המשימה:", "mock_tabs": ["מתי משתמשים", "הערות"],
    "tasks_count": {"1": "משימה אחת", "2": "שתי משימות", "3": "שלוש משימות", "4": "ארבע משימות", "5": "חמש משימות",
                    "6": "שש משימות", "7": "שבע משימות", "8": "שמונה משימות", "9": "תשע משימות", "10": "עשר משימות",
                    "other": "{n} משימות"},
    "topics_count": {"1": "נושא אחד לקריאה", "2": "שני נושאים לקריאה", "3": "שלושה נושאים לקריאה",
                     "4": "ארבעה נושאים לקריאה", "5": "חמישה נושאים לקריאה", "6": "שישה נושאים לקריאה",
                     "7": "שבעה נושאים לקריאה", "8": "שמונה נושאים לקריאה", "9": "תשעה נושאים לקריאה",
                     "10": "עשרה נושאים לקריאה", "other": "{n} נושאים לקריאה"},
}

# ---------------------------------------------------------------- text helpers
LATIN = re.compile(r"([A-Za-z][A-Za-z0-9.+\-/'&]*(?:[ ][A-Za-z0-9(][A-Za-z0-9.+\-/'&()]*)*)")
UI_NOWRAP = 18  # a **ui label** of up to this many visible characters gets class "nw" (no line break)


def _bdi(m):
    w = m.group(1); tail = ""
    while w and w[-1] in ".,'-/&(:;":
        tail = w[-1] + tail; w = w[:-1]
    if w.count("(") < w.count(")") and w.endswith(")"):
        w, tail = w[:-1], ")" + tail
    return "<bdi>" + w + "</bdi>" + tail


def _ui(m):
    x = m.group(1)
    vis = re.sub(r"<[^>]+>", "", x)
    return ('<b class="ui nw">' if len(vis) <= UI_NOWRAP else '<b class="ui">') + x + "</b>"


def T(t):
    """Inline markup: **ui label**, `code`, raw inline tags pass through, auto <bdi> for Latin runs.
    A text given as {"html": "..."} is used verbatim."""
    if t is None:
        return ""
    if isinstance(t, dict):
        return t["html"]
    t = re.sub(r"`(.+?)`", lambda m: '<code dir="ltr">' + m.group(1) + "</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", _ui, t)
    parts = re.split(r"(<[^>]+>)", t)
    out = []; in_code = False
    for p in parts:
        if p.startswith("<"):
            if p.startswith("<code"): in_code = True
            if p.startswith("</code"): in_code = False
            out.append(p)
        elif in_code:
            out.append(p)
        else:
            out.append(LATIN.sub(_bdi, p))
    return "".join(out)


def plain(t):
    """visible text of a content string (markup removed)"""
    return re.sub(r"<[^>]+>", "", T(t))


def esc(t):
    return H.escape(t, quote=True)


def attr(t):
    """attribute value: only a double quote must be escaped (the template never had & or < there)"""
    return t.replace('"', "&quot;")


def fmt(x):
    return f"{x:.3f}"


# ---------------------------------------------------------------- geometry
def pct_box(r, iw, ih):
    x0, y0, x1, y1 = r
    return f"left:{fmt(x0 / iw * 100)}%;top:{fmt(y0 / ih * 100)}%;width:{fmt((x1 - x0) / iw * 100)}%;height:{fmt((y1 - y0) / ih * 100)}%"


def overview(iw, ih):
    """the whole image, letter-boxed into the frame aspect"""
    if iw / ih > A:
        fw = iw; fh = iw / A; return (0, -(fh - ih) / 2, fw)
    fh = ih; fw = ih * A; return (-(fw - iw) / 2, 0, fw)


def auto_view(iw, ih, target=None, area=None):
    """default zoom rectangle (x, y, width) when a step gives no "view":
    the target (or area) with a margin, at least 680 px wide, kept inside the image."""
    box = target or area
    if not box:
        return overview(iw, ih)
    x0, y0, x1, y1 = box
    if area and target:
        x0, y0 = min(x0, area[0]), min(y0, area[1]); x1, y1 = max(x1, area[2]), max(y1, area[3])
    w, h = x1 - x0, y1 - y0
    fw = max(680.0, w + 40, (h + 40) * A)
    if fw > iw:
        fw = float(iw)
    fh = fw / A
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    fx0 = min(max(cx - fw / 2, 0), iw - fw)
    fy0 = cy - fh / 2
    fy0 = min(max(fy0, 0), ih - fh) if fh <= ih else -(fh - ih) / 2
    return (fx0, fy0, fw)


def cv_geom(view, iw):
    """css % geometry of the image canvas so that the view rectangle fills the frame"""
    fx0, fy0, fw = view
    fh = fw / A
    return (iw / fw * 100, -fx0 / fw * 100, -fy0 / fh * 100)


def ptr_pos(t, iw, ih):
    """pointer tip: centre of the box horizontally, 72% down"""
    cx = (t[0] + t[2]) / 2 / iw * 100
    cy = (t[1] + (t[3] - t[1]) * 0.72) / ih * 100
    return cx, cy


# ---------------------------------------------------------------- the guide
class Guide:
    def __init__(self, content, image_size):
        """image_size(name) -> (width, height) of img/<name>"""
        content = json.loads(json.dumps(content))      # private copy: "_num" is added to each module
        self.c = content
        self.ui = dict(UI); self.ui.update(content.get("ui", {}))
        self.isize = image_size
        self.mods = content["modules"]
        for i, m in enumerate(self.mods):
            m["_num"] = i + 1
        self.byid = {m["id"]: m for m in self.mods}
        self.order = [(m, t) for m in self.mods for t in m.get("tasks", [])]
        self.media = set()

    # ------------------------------------------------ small pieces
    def u(self, k, **kw):
        s = self.ui[k]
        return s.format(**kw) if kw else s

    def tid(self, m, t):
        return f'{m["id"]}-{t["id"]}'

    def style(self, m):
        return f'--mc:{m["color"]};--mcd:{m["color_dark"]}'

    def icon(self, ic, extra=""):
        self.media.add(ic["src"])
        kind = "appico" if ic.get("kind") == "app" else "fxico"
        return f'<span class="ico{(" " + extra) if extra else ""} {kind}" aria-hidden="true"><img src="{ic["src"]}" alt=""></span>'

    def vfig(self, cls, label, length, src, poster, aria):
        self.media.add(src); self.media.add(poster)
        return (f'<figure class="{cls}"><figcaption class="vlabel"><span class="vl-ico" aria-hidden="true">▶</span>'
                f'<span class="vl-t">{T(label)} <span class="vl-len">({length})</span></span></figcaption>'
                f'<video src="{src}" poster="{poster}" controls playsinline preload="metadata" aria-label="{attr(aria)}"></video></figure>')

    def foot(self):
        b = self.c["brand"]; f = self.c["footer"]
        self.media.add(b["logo"])
        return (f'<footer class="foot"><img src="{b["logo"]}" alt="{b["name"]}"><span>{f["by"]}</span>'
                f'<a href="{b["url"]}">{f["site_text"]}</a><a class="wa" href="{f["whatsapp_url"]}">{WA_SVG}{f["whatsapp_text"]}</a>'
                f'<a href="{f["phone_url"]}">{f["phone_label"]}<bdi dir="ltr">{f["phone"]}</bdi></a><span>{f["copyright"]}</span></footer>')

    def count_line(self, m):
        nt = len(m.get("tasks", []))
        if "count" in m:
            return m["count"]
        if nt:
            d = self.ui["tasks_count"]; return d.get(str(nt), d["other"].format(n=nt))
        ns = len(m.get("topics", []))
        d = self.ui["topics_count"]; return d.get(str(ns), d["other"].format(n=ns))

    # ------------------------------------------------ blocks
    def note(self, kind, txt):
        ico = {"info": "i", "warn": "!", "rec": "✓"}[kind]
        return (f'<div class="note n-{kind}"><span class="n-ico" aria-hidden="true">{ico}</span><div>'
                f'<b class="n-lab">{self.ui["note_" + kind]}:</b> {T(txt)}</div></div>')

    def table(self, b):
        heads = [T(x) for x in b["head"]]
        th = "".join(f"<th>{h}</th>" for h in heads)
        dth = [attr(re.sub(r"<[^>]+>", "", h)) for h in heads]
        tr = "".join("<tr>" + "".join(f'<td data-th="{dth[i]}">{T(c)}</td>' for i, c in enumerate(r)) + "</tr>" for r in b["rows"])
        return f'<div class="tbl"><table class="{b.get("cls", "")}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'

    def examples(self, exs):
        out = ['<div class="exs">']
        for ex in exs:
            out.append(f'<div class="ex"><div class="ex-h"><span class="ex-t">{T(ex["title"])}</span>'
                       f'<button class="cp" data-copy="{esc(ex["copy"] if "copy" in ex else plain(ex["prompt"]))}">{self.ui["copy"]}</button></div>'
                       f'<div class="ex-p" dir="rtl">{T(ex["prompt"])}</div>'
                       + (f'<div class="ex-w">{T(ex["why"])}</div>' if ex.get("why") else "") + "</div>")
        out.append("</div>")
        return "".join(out)

    def hotmap(self, b):
        img = b["img"]; iw, ih = self.isize(img); self.media.add("img/" + img)
        spots = b["spots"]
        btns = "".join(f'<button class="hs" style="{pct_box(s["box"], iw, ih)}" data-i="{i}" aria-label="{attr(plain(s["title"]))}"><i>{i}</i></button>'
                       for i, s in enumerate(spots, 1))
        items = "".join(f'<div class="hm-i" data-i="{i}"><span class="sn">{i}</span><div><b>{T(s["title"])}</b><p>{T(s["text"])}'
                        + (f' <a href="#{s["link"]}">{self.ui["to_module"]}</a>' if s.get("link") else "") + "</p></div></div>"
                        for i, s in enumerate(spots, 1))
        return (f'<div class="hm"><div class="hm-cv"><img src="img/{img}" alt="{attr(b["alt"])}" width="{iw}" height="{ih}" loading="lazy">'
                f'{btns}</div><div class="hm-list">{items}</div></div>')

    # ------------------------------------------------ diagrams (figure bodies)
    def node(self, n):
        tone = f' nd-{n["tone"]}' if n.get("tone") else ""
        num = f'<span class="n">{n["num"]}</span>' if n.get("num") is not None else ""
        return f'<div class="nd{tone}">{num}<b>{T(n["title"])}</b><span class="nd-s">{T(n["sub"])}</span></div>'

    def flow_item(self, it):
        if "arrow" in it:
            a = it["arrow"]; lab = a.get("label")
            cls = "arr" + (f' arr-{a["tone"]}' if a.get("tone") else "") + (" arr-l" if lab else "")
            return f'<span class="{cls}" aria-hidden="{"false" if lab else "true"}">' + (f"<em>{T(lab)}</em>" if lab else "") + "</span>"
        if "col" in it:
            c = it["col"]
            return ('<div class="fl-col">' + (f'<div class="fl-note">{T(c["note"])}</div>' if c.get("note") else "")
                    + "".join(self.node(n) for n in c["nodes"]) + "</div>")
        return self.node(it)

    def diagram(self, d):
        k = d["kind"]
        if k == "anatomy":   # a sample sentence split into coloured parts, with a key (texts are used as written)
            return ('<div class="anat"><div class="anat-s">' + " ".join(f'<span class="pa pa-{p["key"]}">{p["text"]}</span>' for p in d["parts"])
                    + '</div><div class="anat-c">' + "".join(f'<div class="pac pa-{p["key"]}"><b>{p["title"]}</b><span>{p["desc"]}</span></div>' for p in d["parts"])
                    + "</div></div>")
        if k == "flow":
            body = "".join(f'<div class="fl-row{" fl-eq" if r.get("eq") else ""}">' + "".join(self.flow_item(i) for i in r["items"]) + "</div>" for r in d["rows"])
            if d.get("loop"):
                body += f'<div class="fl-loop"><span class="lp" aria-hidden="true">↻</span><span>{T(d["loop"])}</span></div>'
        elif k == "hub":
            body = (f'<div class="hub4"><div class="h4-c">{self.node(d["center"])}</div>'
                    + "".join(f'<div class="h4-t h4-{i}">{self.node(n)}</div>' for i, n in enumerate(d["spokes"])) + "</div>")
        else:
            raise ValueError("unknown diagram kind: " + k)
        return f'<div class="dgm" role="group" aria-label="{attr(d["aria"])}">{body}</div>'

    def decision(self, b):
        def tgt(r): return f'<span class="dec-ar" aria-hidden="true"></span><a class="dec-t" href="#{r["module"]}">{T(r["tool"])}</a>'
        rows = []
        for r in b["rows"]:
            if r.get("split"):
                subs = "".join(f'<div class="dec-sub"><div class="dec-c">{T(s["when"])}</div>{tgt(s)}</div>' for s in r["split"])
                rows.append(f'<div class="dec-r dec-split"><div class="dec-c dec-c1"><span>{T(r["need"])}</span></div><div class="dec-subs">{subs}</div></div>')
            else:
                rows.append(f'<div class="dec-r"><div class="dec-c dec-c1"><span>{T(r["need"])}</span></div>{tgt(r)}</div>')
        return f'<div class="dec"><div class="dec-h"><span>{T(b["head"][0])}</span><span>{T(b["head"][1])}</span></div>{"".join(rows)}</div>'

    def legend(self, b):
        hl, ptr, area = b["items"]
        return (f'<div class="legend"><div class="lg"><span class="lg-hl"><i>1</i></span><span>{T(hl)}</span></div>'
                f'<div class="lg"><span class="lg-ptr">{PTR}</span><span>{T(ptr)}</span></div>'
                f'<div class="lg"><span class="lg-area"></span><span>{T(area)}</span></div></div>')

    def block(self, b):
        k = b["type"]
        if k == "fig" and "diagram" in b:
            return f'<figure class="dg">{self.diagram(b["diagram"])}<figcaption>{T(b["caption"])}</figcaption></figure>'
        if k == "decision": return self.decision(b)
        if k == "legend": return self.legend(b)
        if k == "helplink": return f'<a href="#{b.get("href", "how-demo")}" class="open-help">{T(b["text"])}</a>'
        if k == "p": return f"<p>{T(b['text'])}</p>"
        if k == "ul": return "<ul>" + "".join(f"<li>{T(i)}</li>" for i in b["items"]) + "</ul>"
        if k == "note": return self.note(b["kind"], b["text"])
        if k == "table": return self.table(b)
        if k == "fig": return f'<figure class="dg">{b["html"]}<figcaption>{T(b["caption"])}</figcaption></figure>'
        if k == "hotmap": return self.hotmap(b)
        if k == "examples": return self.examples(b["items"])
        if k == "html": return b["html"]
        raise ValueError("unknown block type: " + k)

    def blocks(self, bs):
        return "".join(self.block(b) for b in bs)

    def xs(self, sec):
        return (f'<details class="xs"><summary><span class="xs-t">{T(sec["title"])}</span><span class="xs-h" aria-hidden="true">'
                f'<span class="o">{self.ui["xs_open"]}</span><span class="c">{self.ui["xs_close"]}</span><span class="chev"></span></span></summary>'
                f'<div class="xs-b">{self.blocks(sec["blocks"])}</div></details>')

    def xsl(self, secs):
        return '<div class="xsl">' + "".join(self.xs(s) for s in secs) + "</div>"

    # ------------------------------------------------ walkthrough frame
    def frame(self, st, n, mock=False):
        img = st["img"]; iw, ih = self.isize(img); self.media.add("img/" + img)
        tg = st.get("target"); ar = st.get("area")
        view = st.get("view") or auto_view(iw, ih, tg, ar)
        g = cv_geom(view, iw)
        over = ""
        if ar:
            over += f'<span class="area" style="{pct_box(ar, iw, ih)}"></span>'
        if tg:
            over += f'<span class="hl" style="{pct_box(tg, iw, ih)}"><i>{n}</i></span>'
            cx, cy = ptr_pos(tg, iw, ih)
            over += f'<span class="ptr" style="left:{fmt(cx)}%;top:{fmt(cy)}%"' + ("" if mock else ' aria-hidden="true"') + f'>{PTR}</span>'
        style = f"width:{fmt(g[0])}%;left:{fmt(g[1])}%;top:{fmt(g[2])}%"
        data = ""
        if not mock:
            o = cv_geom(overview(iw, ih), iw)
            data = f' data-f="{fmt(g[0])},{fmt(g[1])},{fmt(g[2])}" data-o="{fmt(o[0])},{fmt(o[1])},{fmt(o[2])}"'
        if mock and tg:
            over += f'<span class="co co-hl" style="left:{fmt(tg[0] / iw * 100)}%;top:{fmt(tg[3] / ih * 100)}%">{mock}</span>'
        return (f'<div class="frame"><div class="cv" style="{style}"{data}>'
                f'<img src="img/{img}" alt="" loading="lazy" width="{iw}" height="{ih}">{over}</div></div>')

    # ------------------------------------------------ task page
    def step_all(self, st):
        if "all" in st:
            return T(st["all"])
        if isinstance(st["text"], dict) or isinstance(st.get("detail"), dict):
            raise ValueError("a step with verbatim html needs an explicit 'all'")
        return T(st["text"] + (" " + st["detail"] if st.get("detail") else ""))

    def audio(self, tid, i, st):
        return st.get("audio", f"aud/{tid}-{i}.mp3")

    def task_page(self, m, t, k):
        tid = self.tid(m, t); steps = t["steps"]; n = len(steps)
        ui = self.ui
        out = [f'<section class="page tpage" id="{tid}" data-mod="{m["id"]}" style="{self.style(m)}">'
               f'<a class="back" href="#{m["id"]}">→ {self.u("module_of", num=m["_num"], title=T(m["title"]))}</a><h1>{T(t["title"])}</h1>']
        if t.get("start"):
            out.append(f'<p class="start">{T(t["start"])}</p>')
        voice = t.get("voice", True)
        auds = ""
        if voice:
            for i, st in enumerate(steps, 1):
                a = self.audio(tid, i, st); self.media.add(a)
                auds += f'<i data-a="{a}"></i>'
        out.append(f'<div class="player"' + (" data-voice=1" if voice else "") + f' data-n="{n}">{auds}<div class="bar"><div class="prog">'
                   + "".join(f'<button data-i="{i}" title="{self.u("step", n=i + 1)}">{i + 1}</button>' for i in range(n))
                   + f'</div><div class="icons"><button class="b-replay" title="{ui["replay_title"]}"><span class="bi" aria-hidden="true">↻</span><span class="bl">{ui["replay"]}</span></button>'
                   f'<button class="b-full" title="{ui["full_title"]}"><span class="bi" aria-hidden="true">⤢</span><span class="bl">{ui["full"]}</span></button>'
                   f'<button class="b-help" title="{ui["help_title"]}"><span class="bi" aria-hidden="true">?</span><span class="bl">{ui["help"]}</span></button></div></div>'
                   '<div class="cap" aria-live="polite"></div><div class="stage"><div class="frames">')
        for i, st in enumerate(steps, 1):
            small = f'<small>{T(st["detail"])}</small>' if st.get("detail") else ""
            out.append(f'<div class="fr" data-n="{i}"><div class="fcap"><span class="n">{i}</span><div class="t">{T(st["text"])}{small}</div></div>'
                       + self.frame(st, i) + "</div>")
        out.append(f'</div></div><div class="nav"><button class="prev">{ui["prev"]}</button><button class="next">{ui["next"]}</button></div>')
        # result + link to the next task
        if k + 1 < len(self.order):
            nm, nt = self.order[k + 1]
            lab = (self.u("next_task", title=T(nt["title"])) if nm is m else self.u("next_task_mod", num=nm["_num"], title=T(nt["title"])))
            href = self.tid(nm, nt)
        else:
            lab, href = ui["back_home"], "home"
        out.append(f'<div class="done-box"><p><b>{ui["result"]}</b> {T(t["result"])}</p><a class="nexttask" href="#{href}"><span>{lab}</span></a></div>')
        tabs = [("w", t.get("when")), ("n", t.get("notes")), ("e", t.get("examples")), ("t", t.get("trouble")), ("a", True)]
        tabs = [x for x in tabs if x[1]]
        out.append(f'<div class="more"><span class="more-l">{ui["more"]}</span>'
                   + "".join(f'<button data-p="{tid}-{c}" aria-expanded="false">{ui["tab_" + c]}</button>' for c, _ in tabs) + "</div>")
        for c, _ in tabs:
            if c == "w": body = f'<p>{T(t["when"])}</p>'
            elif c == "n": body = self.blocks(t["notes"])
            elif c == "e": body = self.examples(t["examples"])
            elif c == "t": body = '<ul class="trb">' + "".join(f'<li><b>{T(a)}</b> {T(b)}</li>' for a, b in t["trouble"]) + "</ul>"
            else: body = '<ol class="all">' + "".join(f"<li>{self.step_all(st)}</li>" for st in steps) + "</ol>"
            out.append(f'<div class="panel" id="{tid}-{c}">{body}</div>')
        out.append("</div>" + self.foot() + "</section>")   # closes .player, which holds nav, result, tabs and panels
        return "".join(out)

    # ------------------------------------------------ module page
    def module_page(self, m):
        ui = self.ui; tasks = m.get("tasks", []); num = m["_num"]
        out = [f'<section class="page mod" id="{m["id"]}" style="{self.style(m)}"><header class="mh">{self.icon(m["icon"], "ico-l")}'
               f'<div class="mh-tx"><div class="mk">{ui["module"]} <span class="mnum">{num}</span></div><h1>{T(m["title"])}</h1><p class="goal">{T(m["goal"])}</p>']
        if tasks:
            out.append(f'<div class="mprog" data-mod="{m["id"]}" data-n="{len(tasks)}"><div class="mp-bar"><i></i></div>'
                       f'<span class="mp-t"><b class="mp-d">0</b> {self.u("mprog", n=len(tasks))}</span></div>')
        out.append(f'</div><button class="prt" title="{ui["print_title"]}">{ui["print"]}</button></header>')
        v = m.get("video")
        if v:
            out.append(self.vfig("modvid", v.get("label", self.u("mod_video_label", num=num)), v["length"], v["src"], v["poster"],
                                 v.get("aria", self.u("mod_video_aria", title=plain(m["title"])))))
        if tasks:
            ngroups = sum(1 for t in tasks if t.get("group"))
            cols = m.get("cols", "c3" if len(tasks) == 3 and not ngroups else "c2")
            cards = []
            for t in tasks:
                if t.get("group"):
                    cards.append(f'<h3 class="tgrp">{T(t["group"])}</h3>')
                tid = self.tid(m, t)
                cards.append(f'<a class="tcard" href="#{tid}" data-tid="{tid}"><span class="tc-ok" aria-label="{ui["done_aria"]}">✓</span>'
                             f'<b class="tc-t">{T(t["title"])}</b><span class="tc-w">{T(t["when"])}</span>'
                             f'<span class="tc-go"><span aria-hidden="true">▶</span> {ui["open_demo"]}</span></a>')
            out.append(f'<p class="lead">{ui["lead_tasks"]}</p><div class="tcards {cols}">{"".join(cards)}</div>')
            out.append(self.brief(m))
            if m.get("topics"):
                out.append(f'<h2 class="hh">{ui["more_in_module"]}</h2>{self.xsl(m["topics"])}')
        else:
            out.append(f'<p class="lead">{ui["lead_topics"]}</p>{self.xsl(m.get("topics", []))}')
            out.append(self.brief(m))
        i = self.mods.index(m)
        prv = self.mods[i - 1] if i > 0 else None; nxt = self.mods[i + 1] if i + 1 < len(self.mods) else None
        out.append(f'<nav class="pn" aria-label="{ui["pn_aria"]}">'
                   + (f'<a href="#{prv["id"]}"><span>→ {T(prv["title"])}</span></a>' if prv else f'<a href="#home"><span>{ui["pn_home_prev"]}</span></a>')
                   + (f'<a class="nx" href="#{nxt["id"]}"><span>{T(nxt["title"])} ←</span></a>' if nxt else f'<a class="nx" href="#home"><span>{ui["pn_home_next"]}</span></a>')
                   + "</nav>")
        out.append(self.foot() + "</section>")
        for k, (mm, t) in enumerate(self.order):
            if mm is m:
                out.append(self.task_page(m, t, k))
        return "".join(out)

    def brief(self, m):
        return '<ul class="brief">' + "".join(f"<li>{T(x)}</li>" for x in m.get("brief", [])) + "</ul>"

    # ------------------------------------------------ fixed pages
    def page(self, pid, h1, lead, body):
        return (f'<section class="page" id="{pid}"><h1 class="ph">{T(h1)}</h1>' + (f'<p class="lead">{T(lead)}</p>' if lead else "")
                + f"{body}{self.foot()}</section>")

    def side(self):
        out = [f'<nav class="side" aria-label="{self.ui["side_aria"]}"><div class="side-in">']
        for g in self.c["groups"]:
            out.append(f'<div class="sg"><div class="grp">{T(g["title"])}</div>')
            for i in g["modules"]:
                m = self.byid[i]
                out.append(f'<a href="#{i}" style="{self.style(m)}"><span class="n">{m["_num"]}</span><span class="st">{T(m["title"])}</span></a>')
            out.append("</div>")
        out.append("</div></nav>")
        return "".join(out)

    def home(self):
        h = self.c["home"]; b = self.c["brand"]; self.media.add(b["logo"])
        vids = h.get("videos", [])
        hv = ""
        if vids:
            hv = '<div class="hvids">' + "".join(self.vfig("hvid hvid-1" if i == 0 else "hvid", v["label"], v["length"], v["src"], v["poster"], v.get("aria", plain(v["label"])))
                                                 for i, v in enumerate(vids)) + "</div>"
        doors = "".join(f'<a class="door" href="#{d["page"]}" style="--mc:{d["color"]};--mcd:{d["color_dark"]}">{self.icon(d["icon"], "ico-d")}'
                        f'<b>{T(d["title"])}</b><span>{T(d["text"])}</span><span class="door-go" aria-hidden="true">←</span></a>' for d in h["doors"])
        return (f'<section class="page" id="home"><div class="hero{" has-vid" if vids else ""}"><div class="htext"><div class="hlogo"><img src="{b["logo"]}" alt="{b["name"]}"></div>'
                f'<h1>{T(self.c["title"])}</h1><p class="purpose">{T(h["purpose"])}</p><p class="upd">{T(h["updated"])}</p></div>{hv}</div>'
                f'<p class="lead">{T(h["lead"])}</p><div class="doors">{doors}</div>'
                f'<p class="howlink"><a href="#how">{T(h["howlink"])}</a></p>{self.foot()}</section>')

    def path(self):
        p = self.c["path"]; rows = []
        for k, r in enumerate(p["route"]):
            m = self.byid[r["module"]]
            go = (f'<span class=rt-go-t>{p["start"]}</span>←' if k == 0 else "←")
            rows.append(f'<li><a class="rt{" rt-1" if k == 0 else ""}" href="#{m["id"]}"><span class="rn">{k + 1}</span><span class="rt-b"><b>{T(m["title"])}</b>'
                        f'<span>{T(r.get("text", m["short"]))}</span></span><span class="rt-go">{go}</span></a></li>')
        mo = p.get("more")
        if mo:
            rows.append(f'<li><a class="rt rt-more" href="#{mo["href"]}"><span class="rn" aria-hidden="true">…</span><span class="rt-b"><b>{T(mo["title"])}</b>'
                        f'<span>{T(mo["text"])}</span></span><span class="rt-go">←</span></a></li>')
        return self.page("path", p["h1"], p["lead"], f'<ol class="route">{"".join(rows)}</ol>')

    def find_key(self, m, t):
        """the words the search box matches (data-k): task title, module title and "when", without markup"""
        if t.get("keys"):
            return t["keys"]
        parts = [x if isinstance(x, str) else plain(x) for x in (t["title"], m["title"], t.get("when", ""))]
        return " ".join(parts).replace("**", "")

    def find(self):
        f = self.c["find"]; chips = []; res = []
        for m in self.mods:
            ts = m.get("tasks", [])
            if not ts: continue
            ic = ""
            if m["icon"].get("kind") == "app":
                ic = f'<img class="chip-ic" src="{m["icon"]["src"]}" alt="">'
            chips.append(f'<button class="chip" data-m="{m["id"]}" aria-pressed="false">{ic}{T(m["title"])}</button>')
            for t in ts:
                key = self.find_key(m, t)
                res.append(f'<a class="fx" href="#{self.tid(m, t)}" data-m="{m["id"]}" data-k="{esc(key)}" hidden><b class="fx-t">{T(t["title"])}</b>'
                           f'<span class="fx-m">{self.u("module_of", num=m["_num"], title=T(m["title"]))}</span>'
                           + (f'<span class="fx-w">{T(t["when"])}</span>' if t.get("when") else "") + "</a>")
        body = (f'<div class="fbox"><input class="fq" type="search" dir="rtl" autocomplete="off" placeholder="{attr(f["placeholder"])}" aria-label="{self.ui["find_input_aria"]}"></div>'
                f'<div class="chips" role="group" aria-label="{self.ui["find_chips_aria"]}">{"".join(chips)}</div>'
                f'<p class="f-count" aria-live="polite"></p><div class="fres">{"".join(res)}</div><button class="f-more" hidden></button>')
        return self.page("find", f["h1"], f["lead"], body)

    def modules_page(self):
        p = self.c["modules_page"]
        cards = "".join(f'<a class="mc" href="#{m["id"]}" style="{self.style(m)}">{self.icon(m["icon"])}<span class="mc-b"><span class="mc-k">{self.ui["module"]} <span class="n">{m["_num"]}</span></span>'
                        f'<b>{T(m["title"])}</b><span class="mc-l">{T(m["short"])}</span><span class="mc-c">{self.count_line(m)}</span></span></a>' for m in self.mods)
        return self.page("modules", p["h1"], p["lead"], f'<div class="mcards">{cards}</div>')

    def how(self):
        h = self.c["how"]; ui = self.ui
        v = h.get("video")
        vid = self.vfig("howvid", v["label"], v["length"], v["src"], v["poster"], v.get("aria", plain(v["label"]))) if v else ""
        steps3 = "".join(f'<li><span class="rn">{i}</span><span class="rt-b"><b>{T(s["title"])}</b><span>{T(s["text"])}</span></span></li>'
                         for i, s in enumerate(h["steps"], 1))
        resume = f'<p class="resume" hidden><a class="resume-a" href="#home">{ui["resume"]}</a></p>'
        mk = h["mock"]
        pills = "".join(f'<span class="d">{i}</span>' for i in range(1, mk["current"])) + f'<span class="on">{mk["current"]}</span>' \
            + "".join(f"<span>{i}</span>" for i in range(mk["current"] + 1, mk["total"] + 1))
        mock = ('<div class="pmock" aria-hidden="true">'
                f'<div class="pm-bar"><span class="co">1</span><div class="pm-pills">{pills}</div></div>'
                '<div class="pm-icons"><span class="co">6</span>' + "".join(f'<span class="pi">{x}</span>' for x in ui["mock_pills"]) + "</div>"
                f'<div class="pm-cap"><span class="co">2</span><span class="n">{mk["current"]}</span><span class="t">{T(mk["text"])}</span></div>'
                f'<div class="pm-stage"><span class="co">3</span>{self.frame(mk, mk["current"], mock="4")}</div>'
                f'<div class="pm-nav"><span class="co">5</span><span class="pb">{ui["prev"]}</span><span class="pb nx">{ui["next"]}</span></div>'
                f'<div class="pm-more"><span class="co">7</span><span class="pm-l">{ui["mock_more"]}</span>' + "".join(f'<span class="pt">{x}</span>' for x in ui["mock_tabs"]) + "</div></div>")
        use = ('<div class="use">' + mock + '<ol class="use-l">'
               + "".join(f'<li><span class="sn">{i}</span><span>{T(x)}</span></li>' for i, x in enumerate(h["items"], 1)) + "</ol></div>")
        body = (f'{vid}<ol class="steps3">{steps3}</ol><h2 class="hh" id="how-demo">{T(h["demo_h2"])}</h2>{resume}'
                f'<p class="sublead">{T(h["sublead"])}</p>{use}{resume}')
        return self.page("how", h["h1"], h["lead"], body)

    # ------------------------------------------------ whole document
    def html(self, css, js):
        c = self.c; b = c["brand"]; ui = self.ui
        self.media.add(b["logo"])
        main = self.home() + self.path() + self.find() + self.modules_page() + self.how() + "".join(self.module_page(m) for m in self.mods)
        lb = f'<div id="lb" role="dialog" aria-label="{ui["lb_aria"]}"><button class="x" aria-label="{ui["lb_close"]}">✕</button><div class="lbf"></div></div>'
        return (f'<!DOCTYPE html><html lang="{c.get("lang", "he")}" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
                f'<title>{plain(c["title"])}</title><style>{css}</style></head><body><div class="wrap" dir="rtl" lang="{c.get("lang", "he")}">\n'
                f'<header class="top"><a class="brand" href="{b["url"]}" aria-label="{b["name"]}"><img class="logo" src="{b["logo"]}" alt="{b["name"]}"></a>\n'
                f'<a href="#home" class="top-t">{T(c["title"])}</a><span class="sp"></span>\n'
                f'<a class="hb home-btn" href="#home"><span class="hi" aria-hidden="true">⌂</span><span class="hb-t">{ui["home_btn"]}</span></a>\n'
                f'<button class="hb menu-btn" aria-expanded="false" aria-label="{ui["menu_aria"]}"><span class="hi" aria-hidden="true">☰</span><span class="hb-t">{ui["menu_btn"]}</span></button></header>\n'
                f'<div class="scrim" id="scrim"></div><div class="layout">{self.side()}<main>{main}</main></div>{lb}</div><script>{js}</script></body></html>')


# ---------------------------------------------------------------- app.js / style.css adaptation
JS_TITLE = '"מדריך Microsoft 365 Copilot"'   # the document-title literal inside the stock app.js
JS_STORE = 'cg-'                            # localStorage key prefix inside the stock app.js


def adapt_js(js, content):
    """app.js is the stock script of the template (verbatim from the M365 guide). Two literals in it are
    guide-specific: the document title and the localStorage key prefix; they are swapped here."""
    import json
    title = plain(content["title"])
    js = js.replace(JS_TITLE, json.dumps(title, ensure_ascii=False))
    pre = content.get("storage_prefix", JS_STORE)
    if pre != JS_STORE:
        js = js.replace('"' + JS_STORE + 'voice"', '"' + pre + 'voice"').replace('"' + JS_STORE + 'done"', '"' + pre + 'done"')
    return js
