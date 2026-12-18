"""Downloads Microsoft Fluent "Flat" emoji SVGs into emoji/ so the videos look like the originals.

The original videos were rendered in a browser that drew emoji with Microsoft's Fluent (Windows) flat set,
not Noto. design.emoji_img() uses emoji/<codepoints>.svg when it exists and falls back to Noto otherwise.

    python3 fetch_emoji.py examples/m03.json          # every emoji used in a script
    python3 fetch_emoji.py 🎯 📧 ⚡                    # or list them

Source: https://github.com/microsoft/fluentui-emoji (MIT), folders named by the emoji's CLDR short name.
"""
import json, os, sys, unicodedata, urllib.request, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

BASE = "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets/"
# CLDR short names where they differ from the Unicode character name (folder names of the Fluent repo)
NAMES = {
    "📧": "E-mail", "💡": "Light bulb", "⚡": "High voltage", "📊": "Bar chart", "💬": "Speech balloon",
    "✅": "Check mark button", "✔": "Check mark", "❌": "Cross mark", "⭐": "Star", "⏰": "Alarm clock",
    "📅": "Calendar", "📆": "Tear-off calendar", "🗓": "Spiral calendar", "📝": "Memo", "📄": "Page facing up",
    "📁": "File folder", "📂": "Open file folder", "🔍": "Magnifying glass tilted left", "🔎": "Magnifying glass tilted right",
    "⚙": "Gear", "🛠": "Hammer and wrench", "🤖": "Robot", "👥": "Busts in silhouette", "👤": "Bust in silhouette",
    "📈": "Chart increasing", "📉": "Chart decreasing", "💰": "Money bag", "📌": "Pushpin", "🔗": "Link",
    "🧠": "Brain", "🚀": "Rocket", "🎯": "Bullseye", "🧩": "Puzzle piece", "📚": "Books", "📋": "Clipboard",
    "✨": "Sparkles", "🤔": "Thinking face", "📎": "Paperclip", "🔒": "Locked", "🔁": "Repeat button",
    "🗂": "Card index dividers", "📨": "Incoming envelope", "✉": "Envelope", "📞": "Telephone receiver",
    "🖥": "Desktop computer", "💻": "Laptop", "📱": "Mobile phone", "🌐": "Globe with meridians", "⏱": "Stopwatch",
    "🕒": "Three o’clock", "⚠": "Warning", "ℹ": "Information", "❓": "Red question mark", "👉": "Backhand index pointing left",
}


def candidates(ch):
    base = ch.replace("\ufe0f", "")
    if base in NAMES:
        yield NAMES[base]
    try:
        n = unicodedata.name(base[0]).lower()
    except ValueError:
        return
    for suf in (" sign", " symbol"):
        if n.endswith(suf):
            n = n[: -len(suf)]
    yield n[0].upper() + n[1:]


def fetch(ch):
    os.makedirs(D.EMOJI_DIR, exist_ok=True)
    dst = os.path.join(D.EMOJI_DIR, D.emoji_key(ch) + ".svg")
    if os.path.exists(dst):
        return "have"
    for name in candidates(ch):
        for sub in ("Flat", "Default/Flat"):  # skin-tone emoji keep their files under Default/
            fn = name.lower().replace(" ", "_") + "_flat.svg"
            url = BASE + urllib.parse.quote(f"{name}/{sub}/{fn}")
            try:
                data = urllib.request.urlopen(url, timeout=20).read()
            except Exception:
                continue
            if b"<svg" in data[:400]:
                open(dst, "wb").write(data)
                return name
    return None


def emoji_in_script(path):
    sc = json.load(open(path, encoding="utf-8"))
    out = []
    for s in sc["scenes"]:
        v = s["visual"]
        for it in v.get("items", []):
            tok = it.get("emoji") or it.get("icon") if isinstance(it, dict) else it.split(" ", 1)[0]
            if tok and D.is_emoji(tok):
                out.append(tok)
        for side in ("right", "left"):
            ic = (v.get(side) or {}).get("icon")
            if ic and D.is_emoji(ic):
                out.append(ic)
    return list(dict.fromkeys(out))


if __name__ == "__main__":
    chars = []
    for a in sys.argv[1:]:
        chars += emoji_in_script(a) if a.endswith(".json") else [a]
    bad = 0
    for ch in chars:
        r = fetch(ch)
        print(ch, D.emoji_key(ch), r or "NOT FOUND (add its CLDR name to NAMES; Noto will be used)")
        bad += r is None
    sys.exit(1 if bad else 0)
