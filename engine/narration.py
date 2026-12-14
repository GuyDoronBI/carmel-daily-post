"""Narration helper for the daily video.
Usage: python3 narration.py spec.json
Expects in the spec folder:
  voice/lines.json            {"h0": {"say": "טקסט כפי שנשלח ל-ElevenLabs", "show": "אותו טקסט לכתוביות, עם שמות באנגלית"}, "h1": ..., "intro": ...,
                              "d0".."dN": ..., "q": ..., "ex": ..., "warn": ..., "take": ..., "end": ...}   (a plain string = both)
  voice/<key>.mp3             the ElevenLabs recording of each line (voice Itamar, model eleven_v4)
  voice/<key>.stt.json        the ElevenLabs speech-to-text answer for that recording (the JSON body, with "words")
Does:
  1. prints, per line, what was said vs what the transcript heard, with a similarity score. Lines below 0.85 are marked
     CHECK – the agent must read them and decide (a real mispronunciation = record that line again; a brand name
     written in English by the transcript is fine). Missing files exit with code 2.
  2. writes spec["voice"] and spec["captions"] (always the "show" words: with the transcript's timings when the word count
     matches, otherwise spread over the line's spoken time – never the transcript's own words) back into spec.json.
"""
import json, re, sys, unicodedata
from pathlib import Path

SPEC_PATH = Path(sys.argv[1]).resolve(); BASE = SPEC_PATH.parent; VDIR = BASE / "voice"
spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
lines = json.loads((VDIR / "lines.json").read_text(encoding="utf-8"))

SAME = {"קופיילוט": "copilot", "אקסל": "excel", "פאוור": "power", "אאוטלוק": "outlook", "טימס": "teams", "פלאנר": "planner",
        "ויזיו": "visio", "אז'ור": "azure", "אזור": "azure", "שרפוינט": "sharepoint", "וואן": "one", "דרייב": "drive"}


def norm(w):
    w = "".join(c for c in unicodedata.normalize("NFD", w) if unicodedata.category(c) != "Mn")   # drop niqqud
    w = re.sub(r"[^\w֐-׿]", "", w.lower().replace("-", ""))
    for he, en in SAME.items(): w = w.replace(he, en)
    return w.replace(".", "")


def script_words(text):
    return [w for w in re.split(r"\s+", text.strip()) if w]


import difflib
bad = []; voice = {}; caps = {}
for key, val in lines.items():
    say = val["say"] if isinstance(val, dict) else val; show = val.get("show", say) if isinstance(val, dict) else val
    mp3 = VDIR / f"{key}.mp3"; stt = VDIR / f"{key}.stt.json"
    if not mp3.exists() or not stt.exists(): bad.append(f"{key}: missing recording or transcript"); continue
    body = json.loads(stt.read_text(encoding="utf-8"))
    words = [w for w in body.get("words", []) if w.get("type") == "word"]
    a = " ".join(norm(w) for w in script_words(show)); b = " ".join(norm(w["text"]) for w in words)
    r = difflib.SequenceMatcher(None, a, b).ratio()
    print(f"{'ok   ' if r >= 0.85 else 'CHECK'} {r:.2f} {key}: said «{say}» | heard «{body.get('text', '')}»")
    voice[key] = f"voice/{key}.mp3"
    sw = script_words(show)
    if len(sw) == len(words):
        caps[key] = [[s_, round(w["start"], 2), round(w["end"], 2)] for s_, w in zip(sw, words)]
    elif words:   # counts differ: keep the SCRIPT's words (never the transcript's guesses – Tzafnat 14.12: captions invented words)
        t0, t1 = words[0]["start"], words[-1]["end"]; tot = sum(len(x) + 1 for x in sw); acc = 0; caps[key] = []
        for s_ in sw:
            a0 = t0 + (t1 - t0) * acc / tot; acc += len(s_) + 1; a1 = t0 + (t1 - t0) * acc / tot
            caps[key].append([s_, round(a0, 2), round(a1, 2)])

if bad:
    print("NARRATION FILES MISSING:"); [print(" -", x) for x in bad]; sys.exit(2)
spec["voice"] = voice; spec["captions"] = caps
SPEC_PATH.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"narration: {len(voice)} lines, captions written")
