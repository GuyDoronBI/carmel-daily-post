# -*- coding: utf-8 -*-
"""Prepare and verify the step narration (aud/*.mp3) of a guide.

    python3 narration.py <content.json> --media <dir with aud/> [--manifest <path>] [--merge-say <SAY .py|.json>] [--write]

* lists every step that needs an mp3: key "<module>-<task>-<n>", file, the "say" text (sent to the narrator)
  and the "show" text (the step as displayed, for checking the recording);
* writes the manifest (default <media>/aud/manifest.json);
* checks which mp3 files exist (and their approximate length at 128 kbps);
* --merge-say: copies "say" lines from a SAY dict (python file with SAY = {...} or JSON) into the content
  file where the keys match, and marks each step's "say_status" (missing / check); --write saves the content.

Recording is not done here: the agent records each "say" text through ElevenLabs via Zapier
(voice Itamar l7Q9rbdCC6j3J5dNlOOg, model eleven_v4, output mp3_44100_128), saves it as the step's file,
and runs this script again to verify. See NOTES.md.
"""
import os, re, sys, json, argparse, unicodedata, runpy
import engine

VOICE = {"provider": "ElevenLabs via Zapier", "voice_id": "l7Q9rbdCC6j3J5dNlOOg", "voice_name": "Itamar",
         "model_id": "eleven_v4", "output_format": "mp3_44100_128"}
CHECK_BELOW = 0.5   # share of the step's Hebrew letter-trigrams found in the say text; lower = probably stale


def _norm(s):
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if not unicodedata.combining(ch))
    return re.sub(r"[^\u05d0-\u05ea]+", " ", s)


def _tri(s):
    out = set()
    for w in _norm(s).split():
        w = " " + w + " "
        out |= {w[i:i + 3] for i in range(len(w) - 2)}
    return out


def similarity(show, say):
    a, b = _tri(show), _tri(say)
    return len(a & b) / len(a) if a else 1.0


def show_text(st):
    """the step as the reader sees it (text + detail, markup removed)"""
    if "all" in st:
        return engine.plain(st["all"])
    return engine.plain(st["text"]) + (" " + engine.plain(st["detail"]) if st.get("detail") else "")


def steps(content):
    """(key, task-id, step-number, step, audio path) for every narrated step"""
    for m in content["modules"]:
        for t in m.get("tasks", []):
            if t.get("voice", True) is False:
                continue
            tid = f'{m["id"]}-{t["id"]}'
            for i, st in enumerate(t["steps"], 1):
                yield f"{tid}-{i}", tid, i, st, st.get("audio", f"aud/{tid}-{i}.mp3")


def load_say(path):
    if path.endswith(".py"):
        return runpy.run_path(path)["SAY"]
    return json.load(open(path, encoding="utf-8"))


def merge_say(content, say):
    """put say lines into the steps; mark say_status = missing / check. Returns counts."""
    counts = {"matched": 0, "missing": 0, "check": 0}
    per_task = {}
    for k in say:
        per_task.setdefault(k.rsplit("-", 1)[0], set()).add(k)
    for key, tid, i, st, _ in steps(content):
        st.pop("say_status", None)
        n_steps = sum(1 for _k, t2, *_ in steps(content) if t2 == tid)
        if key not in say:
            st.pop("say", None); st["say_status"] = "missing"; counts["missing"] += 1
            continue
        st["say"] = say[key]; counts["matched"] += 1
        if len(per_task.get(tid, ())) != n_steps or similarity(show_text(st), say[key]) < CHECK_BELOW:
            st["say_status"] = "check"; counts["check"] += 1
    return counts


def manifest(content, media):
    items = []
    for key, tid, i, st, audio in steps(content):
        p = os.path.join(media, audio) if media else None
        exists = bool(p and os.path.exists(p))
        it = {"key": key, "file": audio, "say": st.get("say"), "show": show_text(st),
              "status": st.get("say_status", "ok" if st.get("say") else "missing"), "mp3": exists}
        if exists:
            it["seconds"] = round(os.path.getsize(p) * 8 / 128000, 1)
        items.append(it)
    return {"voice": VOICE, "count": len(items), "items": items}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("content"); ap.add_argument("--media", help="folder with aud/ (to verify the mp3 files)")
    ap.add_argument("--manifest", help="where to write the manifest (default <media>/aud/manifest.json)")
    ap.add_argument("--merge-say", help="SAY dict (.py with SAY = {...}, or .json) to copy into the content")
    ap.add_argument("--write", action="store_true", help="save the content file after --merge-say")
    a = ap.parse_args()
    content = json.load(open(a.content, encoding="utf-8"))
    if a.merge_say:
        c = merge_say(content, load_say(a.merge_say))
        print("say lines: matched {matched}, missing {missing}, to check {check}".format(**c))
        if a.write:
            import extract
            with open(a.content, "w", encoding="utf-8") as f:
                f.write(extract.dumps(content))
            print("updated", a.content)
    man = manifest(content, a.media)
    out = a.manifest or (os.path.join(a.media, "aud", "manifest.json") if a.media else None)
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(man, f, ensure_ascii=False, indent=1)
        print("manifest:", out)
    it = man["items"]
    nomp3 = [x for x in it if not x["mp3"]]
    nosay = [x for x in it if x["status"] == "missing"]
    check = [x for x in it if x["status"] == "check"]
    print(f"steps needing narration: {len(it)}; mp3 present: {len(it) - len(nomp3)}"
          + (f"; mp3 missing: {len(nomp3)}" if a.media else " (no --media: mp3 not checked)"))
    print(f"say text present: {len(it) - len(nosay)}; missing: {len(nosay)}; flagged to check: {len(check)}")
    for x in nomp3 if a.media else []: print("  NO MP3   ", x["file"])
    for x in nosay: print("  NO SAY   ", x["key"], "|", x["show"][:90])
    for x in check: print("  CHECK    ", x["key"], "|", x["show"][:60], "|", (x["say"] or "")[:60])
    sys.exit(1 if (a.media and nomp3) else 0)


if __name__ == "__main__":
    main()
