"""Assembles the filmed "how to use this guide" video from film.py's frames and cards.py's stills.

Port of the lost assemble_v2.py with the paths as arguments.

    python3 assemble.py how.json --cards work/ --scenes work/scenes --aud aud/ --out how.mp4

Inputs
    how.json                    the script (scene ids, order)
    --cards DIR                 cards.py output: title.png, end.png, <sid>_bg.png, mask.png, edge.png
    --scenes DIR                film.py output: <sid>/frames.json = [[t_seconds, "png path"], ...] (paths relative to
                                that folder or absolute), and durations.json = {"s1": 7.4, ...} (optional)
    --aud DIR                   narration per scene: <id>-<sid>.mp3 or <sid>.mp3 (optional; silent without)

How it is put together (as in assemble_v2)
    title  : title.png for D["s0"] (default 4.0 s), fade in 0.5 s from black, no fade out
    filmed : the frames held for their own durations (concat demuxer), fps 30, scaled to 1700x850, given the rounded
             mask (alphamerge), laid on <sid>_bg.png at (110,44), edge.png on top
    end    : end.png for D["end"] (default 2.6 s), fade in 0.3 s, fade out 0.7 s
    audio  : each scene's narration delayed 400 ms (title) or 250 ms (others), padded to the scene length,
             44.1 kHz stereo; the end card is silent; joined and muxed as AAC 160k
Scene length: durations.json if given, else narration + delay + 0.6 s, else the last frame time + 1 s.
"""
import argparse, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import design as D  # noqa: E402

FPS = 30
X, Y = D.WIN[0], D.WIN[1]
FW, FH = D.WIN[2] - D.WIN[0], D.WIN[3] - D.WIN[1]
VENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"failed: {' '.join(cmd[:6])} ...")
    return r.stdout


def media_len(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).strip())


def find_audio(aud, sid, scid):
    if not aud:
        return None
    for n in (f"{sid}-{scid}.mp3", f"{scid}.mp3", f"{sid}-{scid}.wav", f"{scid}.wav"):
        p = os.path.join(aud, n)
        if os.path.exists(p):
            return p
    return None


def still(png, dur, fin, fout, out):
    vf = f"fade=t=in:st=0:d={fin}" if fin else "null"
    if fout:
        vf += f",fade=t=out:st={dur - fout:.3f}:d={fout}"
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", png, "-t", f"{dur:.3f}",
         "-vf", vf + ",format=yuv420p", *VENC, out])


def filmed(sid, frames_json, cards, dur, out, tmp):
    base = os.path.dirname(os.path.abspath(frames_json))
    frames = json.load(open(frames_json))
    frames.sort(key=lambda f: f[0])
    lst = os.path.join(tmp, f"{sid}_frames.txt")
    with open(lst, "w") as f:
        for i, (t, png) in enumerate(frames):
            p = png if os.path.isabs(png) else os.path.join(base, png)
            nxt = frames[i + 1][0] if i + 1 < len(frames) else dur
            f.write(f"file '{p}'\nduration {max(1.0 / FPS, nxt - t):.4f}\n")
        f.write(f"file '{p}'\n")  # concat demuxer: the last file needs repeating for its duration to count
    fc = (f"[0:v]fps={FPS},scale={FW}:{FH},format=rgba[f];[2:v]format=gray,scale={FW}:{FH}[m];[f][m]alphamerge[fm];"
          f"[1:v][fm]overlay={X}:{Y}[b];[b][3:v]overlay=0:0,format=yuv420p[v]")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
         "-loop", "1", "-i", os.path.join(cards, f"{sid}_bg.png"),
         "-loop", "1", "-i", os.path.join(cards, "mask.png"),
         "-loop", "1", "-i", os.path.join(cards, "edge.png"),
         "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}", *VENC, out])


def audio(a, dur, delay_ms, out):
    if a:
        af = f"adelay={delay_ms}|{delay_ms},apad,atrim=0:{dur:.3f},aresample=44100"
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-af", af, "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", out])
    else:
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{dur:.3f}",
             "-c:a", "pcm_s16le", out])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--cards", required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--aud")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sc = json.load(open(a.script, encoding="utf-8"))
    sid_all = sc.get("id", "how")
    durs = {"s0": 4.0, "end": 2.6}
    dj = os.path.join(a.scenes, "durations.json")
    if os.path.exists(dj):
        durs.update(json.load(open(dj)))
    order = ["s0"] + [s["id"] for s in sc["scenes"] if s["id"] not in ("s0", "end")] + ["end"]
    tmp = tempfile.mkdtemp(prefix="how_")
    vids, auds = [], []
    for scid in order:
        au = find_audio(a.aud, sid_all, scid) if scid != "end" else None
        delay = 400 if scid == "s0" else 250
        if scid in durs:
            dur = durs[scid]
        elif au:
            dur = delay / 1000 + media_len(au) + 0.6
        else:
            fr = json.load(open(os.path.join(a.scenes, scid, "frames.json")))
            dur = max(t for t, _ in fr) + 1.0
        dur = round(dur * FPS) / FPS
        v = os.path.join(tmp, f"{scid}.mp4")
        if scid == "s0":
            still(os.path.join(a.cards, "title.png"), dur, 0.5, 0, v)
        elif scid == "end":
            still(os.path.join(a.cards, "end.png"), dur, 0.3, 0.7, v)
        else:
            filmed(scid, os.path.join(a.scenes, scid, "frames.json"), a.cards, dur, v, tmp)
        w = os.path.join(tmp, f"{scid}.wav")
        audio(au, dur, delay, w)
        vids.append(v)
        auds.append(w)
        print(f"{scid:6s} {dur:6.2f}s {'narration' if au else 'silent'}")
    vl, al = os.path.join(tmp, "v.txt"), os.path.join(tmp, "a.txt")
    open(vl, "w").write("".join(f"file '{p}'\n" for p in vids))
    open(al, "w").write("".join(f"file '{p}'\n" for p in auds))
    vv, aa = os.path.join(tmp, "video.mp4"), os.path.join(tmp, "audio.wav")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", vl, "-c", "copy", vv])
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", al, "-c", "copy", aa])
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", vv, "-i", aa, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", a.out])
    poster = os.path.join(a.cards, "poster.jpg")
    if os.path.exists(poster):
        import shutil
        shutil.copy(poster, os.path.splitext(a.out)[0] + "-poster.jpg")
    print("->", a.out, f"{media_len(a.out):.2f}s")


if __name__ == "__main__":
    main()
