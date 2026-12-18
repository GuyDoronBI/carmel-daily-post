"""Films the guide in a browser for the "how to use this guide" video.  Never run in a real browser yet: only a dry
run with a fake browser (mock_playwright/, see README.md) has passed.

Rewritten from scratch (the original film script was lost with engine_v2). It needs Playwright for Python and its
Chromium:  pip install playwright && python3 -m playwright install chromium
For the original look, film on a machine whose Chrome draws emoji with the Windows (Fluent) set.

    python3 film.py how.json --url https://.../m365-copilot-map/index.html --aud aud/ --out work/scenes

how.json scenes (s0 = title card and "end" = end card are not filmed):
    {"id": "s1", "cap": "...", "say": "...",
     "route": "#m3",                       # optional: hash to open before the scene (not filmed while loading)
     "dur": 7.5,                           # optional: else narration length + 0.25 s delay + 0.6 s
     "actions": [                          # run in order while filming; times are relative to the scene start
        {"at": 0.8, "do": "click", "sel": "text=פתיחת ההדגמה"},
        {"at": 2.0, "do": "scroll", "y": 600, "dur": 1.5},      # smooth scroll by y px over dur s
        {"at": 3.0, "do": "hover", "sel": ".task:nth-child(2)"},
        {"at": 4.0, "do": "type", "sel": "input", "text": "..."},
        {"at": 5.0, "do": "key", "key": "Escape"},
        {"at": 5.5, "do": "eval", "js": "..."}                   # any page script (for highlights etc.)
     ]}

Output per scene: <out>/<sid>/f0000.png ... and <out>/<sid>/frames.json = [[t, "f0000.png"], ...] (t = seconds
from the scene start, taken from the real clock, so slow screenshots just hold the previous frame longer), and
<out>/durations.json = {"s1": 7.5, ...}.  assemble.py turns these into the video.
"""
import argparse, json, os, subprocess, sys, time

VIEW = (1700, 850)  # = the window in the video (design.WIN), so frames are used 1:1
FPS = 15            # screenshot rate; assemble.py holds each frame until the next one


def media_len(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def scene_dur(sc, sid, aud):
    if "dur" in sc:
        return float(sc["dur"])
    for n in (f"{sid}-{sc['id']}.mp3", f"{sc['id']}.mp3"):
        p = os.path.join(aud or "", n)
        if aud and os.path.exists(p):
            return 0.25 + media_len(p) + 0.6
    return max(3.0, len(sc.get("say", "").split()) / 2.6 + 0.85)


def act(page, a):
    do = a["do"]
    if do == "click":
        page.click(a["sel"])
    elif do == "hover":
        page.hover(a["sel"])
    elif do == "type":
        page.fill(a["sel"], "")
        page.type(a["sel"], a["text"], delay=a.get("delay", 60))
    elif do == "key":
        page.keyboard.press(a["key"])
    elif do == "scroll":
        # smooth scroll handled by the page so frames keep flowing
        page.evaluate("""([y, ms]) => { const s = window.scrollY, t0 = performance.now();
            const f = now => { const p = Math.min(1, (now - t0) / ms), e = p * p * (3 - 2 * p);
                window.scrollTo(0, s + y * e); if (p < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); }""",
                      [a["y"], int(a.get("dur", 1.0) * 1000)])
    elif do == "eval":
        page.evaluate(a["js"])
    else:
        raise SystemExit(f"unknown action {do}")


def film_scene(page, sc, dur, outdir):
    os.makedirs(outdir, exist_ok=True)
    actions = sorted(sc.get("actions", []), key=lambda a: a.get("at", 0))
    frames, k, t0 = [], 0, time.monotonic()
    while True:
        t = time.monotonic() - t0
        if t >= dur:
            break
        while actions and actions[0].get("at", 0) <= t:
            act(page, actions.pop(0))
        name = f"f{k:04d}.png"
        page.screenshot(path=os.path.join(outdir, name))
        frames.append([round(t, 3), name])
        k += 1
        nxt = t0 + k / FPS
        time.sleep(max(0, nxt - time.monotonic()))
    json.dump(frames, open(os.path.join(outdir, "frames.json"), "w"))
    return len(frames)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--url", required=True, help="the guide page (https://... or file:///...)")
    ap.add_argument("--aud")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sc = json.load(open(a.script, encoding="utf-8"))
    from playwright.sync_api import sync_playwright
    durs = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        page = br.new_page(viewport={"width": VIEW[0], "height": VIEW[1]}, device_scale_factor=1, locale="he-IL")
        page.goto(a.url, wait_until="networkidle")
        for s in sc["scenes"]:
            if s["id"] in ("s0", "end"):
                continue
            if s.get("route"):
                page.goto(a.url.split("#")[0] + s["route"], wait_until="networkidle")
                page.wait_for_timeout(600)
            d = scene_dur(s, sc.get("id", "how"), a.aud)
            last = max([x.get("at", 0) for x in s.get("actions", [])] or [0])
            if last + 1.0 > d:  # an action after the scene's end would be dropped silently
                print(f"{s['id']}: actions run until {last}s, scene lengthened from {d:.2f}s to {last + 1.0:.2f}s")
                d = last + 1.0
            n = film_scene(page, s, d, os.path.join(a.out, s["id"]))
            durs[s["id"]] = round(d, 3)
            print(f"{s['id']:6s} {d:5.2f}s {n} frames")
        br.close()
    json.dump(durs, open(os.path.join(a.out, "durations.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
