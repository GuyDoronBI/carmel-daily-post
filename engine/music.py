"""Music for the daily video: a different groove every day, arranged to follow the video's sections.

Every day gets a style (rotates by date: deep house / nu disco / R&B groove / synth funk) and its own
key, tempo, chord progression, bass line, chord rhythm, melody and sounds (all drawn from a seed).
The arrangement follows the video: build-up in the hook, drop on the name reveal, full groove in the
demo with fills on each step, a "stop" on the example question, a lift on the example cards, a darker
half-time feel in the "חשוב לדעת" part, a breakdown on the takeaway and a final drop on the end card.

spec.json may hold  "music": {"style": "nu_disco", "seed": 123}  (both optional).
Test without video:  python3 music.py out.wav [style] [seed]
"""
import datetime, hashlib, sys, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
Q = {"m7": [0, 3, 7, 10], "m9": [0, 3, 7, 10, 14], "m11": [0, 3, 7, 10, 14, 17], "maj7": [0, 4, 7, 11],
     "maj9": [0, 4, 7, 11, 14], "7": [0, 4, 7, 10], "9": [0, 4, 7, 10, 14], "sus": [0, 5, 7, 10, 14], "6/9": [0, 4, 7, 9, 14]}
PROGS = [[(0, "m9"), (8, "maj7"), (3, "maj9"), (10, "sus")],
         [(0, "m9"), (5, "m9"), (10, "9"), (3, "maj7")],
         [(5, "m9"), (7, "m7"), (0, "m9"), (0, "m11")],
         [(0, "m9"), (5, "9"), (0, "m9"), (5, "9")],
         [(8, "maj9"), (10, "sus"), (0, "m9"), (0, "m11")],
         [(0, "m11"), (3, "maj7"), (5, "m9"), (7, "m7")]]
LIFTS = [[(3, "maj9"), (10, "6/9"), (8, "maj7"), (5, "m9")],
         [(8, "maj9"), (3, "maj9"), (10, "sus"), (10, "9")],
         [(5, "m9"), (3, "maj9"), (8, "maj7"), (10, "sus")]]
TENSE = [[(0, "m11"), (1, "maj7"), (0, "m11"), (10, "sus")],
         [(0, "m9"), (0, "m9"), (8, "maj7"), (7, "7")],
         [(0, "m11"), (8, "maj7"), (1, "maj7"), (7, "sus")]]

STYLES = {
    "deep_house": dict(he="דיפ האוס", bpm=(118, 124), swing=(0.04, 0.10), chord="epiano", lead="bell", bass="sub", drums="house", duck=0.4),
    "nu_disco": dict(he="ניו דיסקו", bpm=(112, 118), swing=(0.0, 0.06), chord="pluck", lead="lead", bass="octave", drums="disco", duck=0.45),
    "rnb_groove": dict(he="גרוב R&B", bpm=(94, 102), swing=(0.16, 0.26), chord="epiano", lead="marimba", bass="glide", drums="rnb", duck=0.7),
    "synth_funk": dict(he="סינת' פאנק", bpm=(106, 114), swing=(0.06, 0.14), chord="brass", lead="lead", bass="slap", drums="funk", duck=0.5),
    "chill_pop": dict(he="צ'יל פופ", bpm=(88, 94), swing=(0.10, 0.18), chord="pluck", lead="bell", bass="sub", drums="rnb", duck=0.6),   # 5th style: one music style per content type (Carmel)
}
ORDER = ["deep_house", "nu_disco", "rnb_groove", "synth_funk"]

# chord rhythms per bar: (16th step, length in 16ths, velocity)
CHORD_RHY = {
    "epiano": [[(2, 2, 1), (6, 1, .7), (10, 3, .9), (14, 1, .6)], [(0, 6, 1), (7, 2, .75), (10, 5, .9)], [(3, 2, 1), (7, 2, .8), (11, 2, .9), (14, 2, .7)]],
    "pluck": [[(2, 1, 1), (3, 1, .7), (6, 1, .9), (10, 1, 1), (11, 1, .7), (14, 1, .9)], [(0, 1, 1), (3, 1, .8), (6, 2, .9), (8, 1, .7), (11, 1, .9), (14, 1, .8)]],
    "brass": [[(0, 2, 1), (3, 1, .8), (6, 3, .9), (14, 2, .8)], [(2, 2, 1), (7, 1, .8), (10, 2, 1)]],
}
# bass per bar: (step, length, semitones from chord root, velocity)
BASS = {
    "sub": [[(2, 2, 0, 1), (6, 2, 0, .9), (10, 2, 0, 1), (14, 1, 0, .8), (15, 1, 12, .7)], [(0, 3, 0, 1), (3, 1, 0, .8), (6, 2, 7, .9), (10, 3, 0, 1), (14, 2, 10, .8)]],
    "octave": [[(i * 2, 1, 12 * (i % 2), 1 - .15 * (i % 2)) for i in range(8)], [(0, 1, 0, 1), (2, 1, 12, .8), (3, 1, 0, .7), (6, 1, 12, .8), (8, 1, 0, 1), (10, 1, 12, .8), (12, 1, 7, .8), (14, 1, 12, .8)]],
    "glide": [[(0, 6, 0, 1), (7, 3, 0, .8), (10, 2, 7, .8), (12, 4, 10, .9)], [(0, 3, 0, 1), (3, 5, 0, .8), (10, 2, 3, .8), (12, 4, 5, .9)]],
    "slap": [[(0, 1, 0, 1), (3, 1, 12, .9), (4, 1, 0, .8), (6, 1, 0, .9), (8, 1, 0, 1), (10, 1, 12, .9), (11, 1, 10, .8), (14, 1, 7, .9)],
             [(0, 2, 0, 1), (3, 1, 0, .8), (5, 1, 12, .9), (8, 1, 0, 1), (11, 1, 12, .9), (13, 1, 10, .8), (14, 2, 7, .9)]],
}
# melody rhythms for 2 bars (16th steps, length)
MEL_RHY = [[(0, 2), (3, 1), (4, 2), (6, 2), (10, 3), (14, 2), (16, 2), (19, 1), (20, 3), (24, 4), (30, 2)],
           [(2, 2), (4, 1), (6, 3), (10, 2), (12, 4), (18, 2), (20, 2), (22, 2), (26, 6)],
           [(0, 3), (3, 3), (6, 2), (8, 4), (14, 2), (16, 3), (19, 3), (22, 2), (24, 6)]]


def pick(cfg=None, date=None):
    cfg = cfg or {}
    date = date or datetime.date.today()
    seed = int(cfg.get("seed", date.toordinal()))
    style = cfg.get("style") or ORDER[seed % len(ORDER)]
    rng = np.random.default_rng(int(hashlib.md5(f"{style}{seed}".encode()).hexdigest()[:8], 16))
    st = STYLES[style]
    return dict(st, style=style, seed=seed, rng=rng, bpm=int(rng.integers(st["bpm"][0], st["bpm"][1] + 1)))


hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
tt = lambda d: np.arange(max(1, int(d * SR))) / SR


def lp(x, f, order=2): return sosfilt(butter(order, min(f, SR * 0.45), "low", fs=SR, output="sos"), x)
def hp(x, f, order=2): return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)
def bp(x, a, b_, order=2): return sosfilt(butter(order, [a, b_], "band", fs=SR, output="sos"), x)


def gate(sig, dur, a=0.004, r=0.08):
    n = len(sig); t = np.arange(n) / SR; e = np.minimum(1, t / a)
    e = np.where(t > dur, np.exp(-(t - dur) / r * 3), e); return sig * e


class Synth:
    def __init__(self, rng):
        self.rng = rng; self.cache = {}
        self.ep_index = rng.uniform(1.6, 3.2); self.bright = rng.uniform(0.6, 1.4); self.det = rng.uniform(0.003, 0.008)
        self.noise = rng.standard_normal(SR * 4)

    def note(self, inst, m, dur):
        key = (inst, m, round(dur, 3))
        if key not in self.cache: self.cache[key] = getattr(self, inst)(hz(m), dur)
        return self.cache[key]

    def additive(self, f, length, amp, dec, phase=True, det=0.0):
        t = tt(length); out = np.zeros_like(t); kmax = max(1, min(40, int(9000 / f)))
        for k in range(1, kmax + 1):
            a = amp(k)
            if a == 0: continue
            ph = self.rng.uniform(0, 6.28) if phase else 0
            out += a * np.sin(2 * np.pi * k * f * (1 + det) * t + ph) * np.exp(-dec(k) * t)
        return out

    def epiano(self, f, dur):
        t = tt(dur + 0.6); I = self.ep_index * np.exp(-t * 5) + 0.25
        s = np.sin(2 * np.pi * f * t + I * np.sin(2 * np.pi * f * t)) * np.exp(-t * 1.6)
        s += 0.18 * np.sin(2 * np.pi * f * 7.02 * t) * np.exp(-t * 18)
        s *= 1 + 0.12 * np.sin(2 * np.pi * 4.5 * t)
        return gate(s, dur, 0.003, 0.15) * 0.5

    def pluck(self, f, dur):
        b = self.bright
        s = self.additive(f, dur + 0.25, lambda k: 1 / k, lambda k: 9 + 2.2 * k / b)
        s += self.additive(f, dur + 0.25, lambda k: 1 / k, lambda k: 9 + 2.2 * k / b, det=self.det) * 0.7
        return gate(s, dur, 0.002, 0.06) * 0.35

    def brass(self, f, dur):
        t = tt(dur + 0.2)
        s = self.additive(f, dur + 0.2, lambda k: (1 / k) * (1 if k < 12 else 0.3), lambda k: 1.5 + 0.9 * k / self.bright)
        s += self.additive(f, dur + 0.2, lambda k: 1 / k if k < 12 else 0, lambda k: 1.5 + 0.9 * k, det=self.det * 1.5) * 0.6
        s *= np.minimum(1, t / 0.018)
        return gate(s, dur, 0.015, 0.07) * 0.28

    def pad(self, f, dur):
        cut = 1400 * self.bright
        s = sum(self.additive(f, dur + 0.8, lambda k: (1 / k) / (1 + (k * f / cut) ** 2), lambda k: 0.0, det=d) for d in (-self.det, 0, self.det))
        t = tt(dur + 0.8); s *= np.minimum(1, t / 0.35)
        return gate(s, dur, 0.35, 0.5) * 0.12

    def sub(self, f, dur):
        t = tt(dur + 0.08); s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t) * np.exp(-t * 8)
        return gate(s, dur, 0.004, 0.04) * 0.55

    def octave(self, f, dur):
        s = self.additive(f, dur + 0.08, lambda k: 1 / k, lambda k: 5 + 3.5 * k)
        return gate(s, dur, 0.003, 0.03) * 0.5

    def glide(self, f, dur):
        t = tt(dur + 0.12); s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 3)
        return gate(s, dur, 0.01, 0.08) * 0.62

    def slap(self, f, dur):
        s = self.additive(f, dur + 0.08, lambda k: 1 / k, lambda k: 4 + 6 * k / self.bright)
        t = tt(dur + 0.08); s += 0.4 * np.sin(2 * np.pi * f * t)
        return gate(s, dur, 0.002, 0.03) * 0.45

    def bell(self, f, dur):
        t = tt(dur + 1.0); I = 3 * np.exp(-t * 4)
        s = np.sin(2 * np.pi * f * t + I * np.sin(2 * np.pi * f * 3.5 * t)) * np.exp(-t * 2.2)
        return gate(s, dur, 0.002, 0.4) * 0.3

    def marimba(self, f, dur):
        t = tt(dur + 0.6)
        s = np.sin(2 * np.pi * f * t) * np.exp(-t * 4) + 0.3 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 18) + 0.1 * np.sin(2 * np.pi * f * 9.9 * t) * np.exp(-t * 40)
        return s * 0.4

    def lead(self, f, dur):
        t = tt(dur + 0.15); vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.3)
        ph = 2 * np.pi * f * np.cumsum(vib) / SR
        s = sum((1 / k) / (1 + (k * f / (2500 * self.bright)) ** 2) * np.sin(k * ph) for k in range(1, 16, 2))
        s += 0.5 * sum((1 / k) / (1 + (k * f / 2000) ** 2) * np.sin(k * ph * 1.004) for k in range(1, 12))
        return gate(s, dur, 0.01, 0.1) * 0.16

    # ---- drums
    def drum(self, name, v=1.0):
        key = ("drum", name)
        if key not in self.cache: self.cache[key] = getattr(self, "d_" + name)()
        return self.cache[key] * v

    def nz(self, d): return self.noise[:int(d * SR)].copy()

    def d_kick(self):
        t = tt(0.5); f = 46 + 130 * np.exp(-t * 30)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6.5)
        c = hp(self.nz(0.5), 3000) * np.exp(-t * 300) * 0.3
        return np.tanh((s + c) * 1.4) * 0.95

    def d_clap(self):
        t = tt(0.35); n = bp(self.nz(0.35), 900, 3500); e = np.zeros_like(t)
        for o in (0, 0.011, 0.022): e += (t >= o) * np.exp(-np.maximum(0, t - o) * 90)
        e += (t >= 0.03) * np.exp(-np.maximum(0, t - 0.03) * 16) * 0.6
        return n * e * 1.3

    def d_snare(self):
        t = tt(0.3); tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 25)
        return (tone * 0.6 + bp(self.nz(0.3), 1500, 9000) * np.exp(-t * 15) * 1.1) * 0.8

    def d_hat(self): t = tt(0.07); return hp(self.nz(0.07), 7500) * np.exp(-t * 65) * 0.5
    def d_ohat(self): t = tt(0.4); return hp(self.nz(0.4), 6500) * np.exp(-t * 9) * 0.32
    def d_shaker(self): t = tt(0.08); return bp(self.nz(0.08), 4500, 11000) * np.minimum(1, t / 0.012) * np.exp(-t * 45) * 0.35

    def d_rim(self):
        t = tt(0.06); return (np.sin(2 * np.pi * 1700 * t) + 0.6 * np.sin(2 * np.pi * 820 * t)) * np.exp(-t * 90) * 0.35

    def d_tom(self):
        t = tt(0.4); f = 120 + 90 * np.exp(-t * 18); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) * 0.7

    def d_crash(self):
        t = tt(3.0); n = hp(self.nz(3.0), 3500) * np.exp(-t * 1.4)
        m = sum(np.sign(np.sin(2 * np.pi * fr * t)) for fr in (3410, 4870, 5930, 7210)) * 0.04 * np.exp(-t * 2.5)
        return (n + hp(m, 3000)) * 0.32

    def d_impact(self):
        t = tt(2.2); f = 75 * np.exp(-t * 1.2) + 30
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
        return np.tanh((s + lp(self.nz(2.2), 300) * np.exp(-t * 4) * 0.6) * 1.5) * 0.8

    def d_whoosh(self):
        t = tt(0.45); prog = t / t[-1]
        lo, hi = bp(self.nz(0.45), 400, 1500), bp(self.nz(0.45), 2500, 9000)
        return (lo * (1 - prog) + hi * prog) * np.sin(np.pi * prog) ** 2 * 0.5

    def riser(self, length):
        t = tt(length); prog = t / t[-1]; n = self.noise[:len(t)] if len(t) <= len(self.noise) else np.resize(self.noise, len(t))
        bands = [bp(n, a, b_) for a, b_ in ((200, 800), (800, 2500), (2500, 7000), (6000, 14000))]
        x = prog * 3; s = np.zeros_like(t)
        for i, bd in enumerate(bands): s += bd * np.clip(1 - np.abs(x - i), 0, 1)
        tone = np.sin(2 * np.pi * np.cumsum(220 * 2 ** (prog * 2.5)) / SR) * 0.15
        return (s + tone) * prog ** 2 * 0.55

    def downlifter(self, length): return self.riser(length)[::-1] * 0.8


class Song:
    def __init__(self, P):
        self.P = P; self.rng = P["rng"]; self.B = 60 / P["bpm"]; self.sw = self.rng.uniform(*P["swing"])
        self.syn = Synth(self.rng); r = self.rng
        self.key = int(r.integers(57, 65))  # A3..E4 area as the key centre
        self.prog = PROGS[r.integers(len(PROGS))]; self.lift = LIFTS[r.integers(len(LIFTS))]; self.tense = TENSE[r.integers(len(TENSE))]
        cr = CHORD_RHY.get(P["chord"], CHORD_RHY["epiano"]); self.crhy = cr[r.integers(len(cr))]
        self.bass = BASS[P["bass"]][r.integers(len(BASS[P["bass"]]))]
        self.motif = self.make_motif(); self.counter = self.make_motif(alt=True)

    def make_motif(self, alt=False):
        r = self.rng; rhy = MEL_RHY[r.integers(len(MEL_RHY))]
        scale = [0, 3, 5, 7, 10]; pos = int(r.integers(4, 8)); notes = []
        for step, ln in rhy:
            pos = int(np.clip(pos + r.choice([-2, -1, -1, 1, 1, 2, 0]), 2, 10))
            if step in (0, 16): pos = [5, 7, 4, 6][r.integers(4)]
            notes.append((step, ln, 12 * (pos // 5) + scale[pos % 5] + (5 if alt else 0)))
        return notes

    # time helpers
    def T(self, beat, step=0):
        s = step % 4; return (beat + step // 4) * self.B + s * self.B / 4 + (self.sw * self.B / 4 if s % 2 else 0)

    def setup(self, sections, total_beats):
        self.total = total_beats; self.n = int((total_beats * self.B + 3) * SR)
        self.music = np.zeros((self.n, 2)); self.drums = np.zeros((self.n, 2)); self.send = np.zeros((self.n, 2)); self.dsend = np.zeros((self.n, 2))
        self.kicks = []; self.sections = sections

    def put(self, sig, t, bus="music", pan=0.0, gain=1.0, rev=0.0):
        s = int(t * SR)
        if s >= self.n or s < 0 or gain == 0: return
        e = min(self.n, s + len(sig)); x = sig[:e - s] * gain
        L, R = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        tgt = self.music if bus == "music" else self.drums
        tgt[s:e, 0] += x * L * 1.41; tgt[s:e, 1] += x * R * 1.41
        if rev: snd = self.send if bus == "music" else self.dsend; snd[s:e, 0] += x * L * rev; snd[s:e, 1] += x * R * rev

    def chord_at(self, prog, lb):
        root, q = prog[(int(lb) // 4) % len(prog)]
        notes = [self.key + root + i for i in Q[q]]
        notes = [m - 12 * round((m - 64) / 12) if abs(m - 64) > 6 else m for m in notes]
        b = self.key + root
        while b > 45: b -= 12
        return b, sorted(set(notes))

    # ---- layers (each plays one bar starting at global beat gb, local beat lb)
    def kick(self, gb, steps=(0, 4, 8, 12), v=1.0):
        for s in steps: t = self.T(gb, s); self.put(self.syn.drum("kick"), t, "drums", 0, v); self.kicks.append(t)

    def drums_bar(self, gb, lvl, half=False, bar_beats=4):
        d = self.P["drums"]; S = self.syn; r = self.rng; steps = range(int(bar_beats * 4))
        if lvl >= 2:
            if half: self.kick(gb, [s for s in (0, 8) if s < bar_beats * 4], 0.9)
            elif d == "rnb": self.kick(gb, [s for s in (0, 7, 10) if s < bar_beats * 4])
            elif d == "funk": self.kick(gb, [s for s in (0, 6, 10) if s < bar_beats * 4])
            else: self.kick(gb, [s for s in (0, 4, 8, 12) if s < bar_beats * 4])
        for s in steps:
            t = self.T(gb, s); hv = 0.55 + 0.45 * r.random()
            if s % 8 == 4 and lvl >= 2 and not half:
                self.put(S.drum("snare" if d == "rnb" else "clap"), t, "drums", 0.05, 0.85, 0.25 if d == "rnb" else 0.12)
                if d in ("disco", "funk"): self.put(S.drum("snare"), t, "drums", -0.05, 0.35)
            if half and s == 8 and lvl >= 2: self.put(S.drum("clap"), t, "drums", 0, 0.8, 0.35)
            if lvl >= 1:
                if d == "house" and s % 4 == 2: self.put(S.drum("ohat"), t, "drums", 0.25, 0.7)
                if d == "disco":
                    if s % 4 == 2: self.put(S.drum("ohat"), t, "drums", 0.25, 0.8)
                    else: self.put(S.drum("hat"), t, "drums", 0.3, 0.5 * hv)
                if d in ("rnb", "funk"): self.put(S.drum("hat"), t, "drums", 0.3, (0.9 if s % 2 == 0 else 0.5) * hv)
                if d == "house": self.put(S.drum("shaker"), t, "drums", -0.35, 0.45 * hv)
            if lvl >= 3:
                if d == "rnb" and s in (3, 11): self.put(S.drum("rim"), t, "drums", -0.4, 0.5)
                if d == "funk" and s in (6, 14): self.put(S.drum("rim"), t, "drums", -0.4, 0.5)
                if d in ("house", "disco") and s % 2 == 1: self.put(S.drum("shaker"), t, "drums", -0.4, 0.35 * hv)
            if half and lvl >= 1: self.put(S.drum("rim"), t, "drums", -0.3, 0.25 * hv)

    def bass_bar(self, gb, lb, prog, v=1.0, pedal=False, bar_beats=4):
        root, _ = self.chord_at(prog, lb)
        if pedal: root, _ = self.chord_at(prog, 0)
        pat = [(s, 1, 0 if i % 2 == 0 else 12, 1 - .2 * (i % 2)) for i, s in enumerate(range(0, 16, 2))] if pedal else self.bass
        for s, ln, iv, vel in pat:
            if s >= bar_beats * 4: continue
            self.put(self.syn.note(self.P["bass"], root + iv, ln * self.B / 4 * 0.92), self.T(gb, s), "music", 0, v * vel)

    def chords_bar(self, gb, lb, prog, v=1.0, bar_beats=4, sparse=False):
        _, notes = self.chord_at(prog, lb); inst = self.P["chord"]
        for s, ln, vel in self.crhy:
            if s >= bar_beats * 4 or (sparse and s not in (0, 2, 3)): continue
            for j, m in enumerate(notes):
                self.put(self.syn.note(inst, m, ln * self.B / 4), self.T(gb, s) + j * 0.004, "music", (j / max(1, len(notes) - 1) - .5) * 0.6, v * vel * 0.55, 0.25)

    def pad_bar(self, gb, lb, prog, v=1.0, bar_beats=4):
        _, notes = self.chord_at(prog, lb)
        for j, m in enumerate(notes[:4]):
            self.put(self.syn.note("pad", m, bar_beats * self.B), self.T(gb), "music", (j % 2 - .5) * 0.8, v, 0.4)

    def melody(self, gb, beats, motif, v=1.0, octave=0, sparse=False):
        inst = self.P["lead"]
        for rep in range(int(np.ceil(beats / 8))):
            for k, (s, ln, iv) in enumerate(motif):
                if sparse and k % 2: continue
                b0 = rep * 8 + s / 4
                if b0 >= beats: break
                if rep % 2 == 1 and k == len(motif) - 1: iv -= 2
                m = self.key + iv + octave
                self.put(self.syn.note(inst, m, ln * self.B / 4 * 0.9), self.T(gb + rep * 8, s), "music", 0.15, v, 0.35)
                self.put(self.syn.note(inst, m, ln * self.B / 4 * 0.9), self.T(gb + rep * 8, s) + self.B * 0.75, "music", -0.5, v * 0.25, 0.3)

    def roll(self, gb_end, beats=4, v=1.0):
        t0 = (gb_end - beats) * self.B; n = beats * 4
        for i in range(n):
            div = 1 if i < n / 2 else 2
            for k in range(div):
                frac = (i + k / div) / n
                self.put(self.syn.drum("snare"), t0 + (i + k / div) * self.B / 4, "drums", 0, (0.15 + 0.6 * frac ** 1.5), 0.2)

    def fill(self, gb_end):
        for k, s in enumerate((0, 1, 2, 3)):
            self.put(self.syn.drum("tom"), (gb_end - 1) * self.B + s * self.B / 4, "drums", 0.4 - k * 0.25, 0.55)

    # ---- arrangement
    def render(self, sections, total_beats, cues=()):
        self.setup(sections, total_beats); S = self.syn; B = self.B
        lp_mask = np.ones(self.n)
        def mask(b0, b1, v0, v1):
            s, e = int(b0 * B * SR), min(self.n, int(b1 * B * SR)); lp_mask[s:e] = np.linspace(v0, v1, e - s)
        for sec in sections:
            kind, b0, b1 = sec[0], sec[1], sec[2]; marks = sec[3] if len(sec) > 3 else []; n = b1 - b0
            bars = [(b0 + i, i, min(4, n - i)) for i in range(0, n, 4)]
            if kind == "hook":
                mask(b0, b1, 0.0, 0.55)
                for gb, lb, bl in bars:
                    self.pad_bar(gb, lb, self.prog, 1.0, bl); self.chords_bar(gb, lb, self.prog, 0.5, bl, sparse=lb < 8)
                    self.drums_bar(gb, 2 if lb >= 8 else 1, bar_beats=bl) if lb >= 4 else None
                    if lb >= 8: self.bass_bar(gb, lb, self.prog, 0.7, bar_beats=bl)
                self.put(S.riser(4 * B), (b1 - 4) * B, "music", 0, 0.9, 0.3); self.roll(b1, 4, 0.9)
                self.cut(b1 - 0.5, b1)
            elif kind in ("intro", "end"):
                self.put(S.drum("impact"), b0 * B, "drums", 0, 0.9, 0.3); self.put(S.drum("crash"), b0 * B, "drums", 0.3, 0.8, 0.3)
                last = b1 - 4 if kind == "end" else b1
                for gb, lb, bl in bars:
                    if gb >= last: break
                    self.drums_bar(gb, 3 if kind == "end" else 2, bar_beats=bl); self.bass_bar(gb, lb, self.prog, 1.0, bar_beats=bl)
                    self.chords_bar(gb, lb, self.prog, 0.9, bl); self.pad_bar(gb, lb, self.prog, 0.5, bl)
                if kind == "end":
                    self.melody(b0, last - b0, self.motif, 1.0)
                    _, notes = self.chord_at(self.prog, 0); root, _ = self.chord_at(self.prog, 0)
                    for m in notes: self.put(S.note("pad", m, 3 * B), last * B, "music", 0, 1.6, 0.6); self.put(S.note(self.P["chord"], m, 1.5 * B), last * B, "music", 0, 0.6, 0.6)
                    self.put(S.note(self.P["bass"], root, 1.5 * B), last * B, "music", 0, 1.0)
                    self.put(S.drum("kick"), last * B, "drums", 0, 1.0); self.put(S.drum("crash"), last * B, "drums", 0, 0.9, 0.5)
            elif kind == "demo":
                for gb, lb, bl in bars:
                    self.drums_bar(gb, 2 if lb < 16 else 3, bar_beats=bl); self.bass_bar(gb, lb, self.prog, 1.0, bar_beats=bl)
                    self.chords_bar(gb, lb, self.prog, 0.8, bl); self.pad_bar(gb, lb, self.prog, 0.4, bl)
                self.melody(b0 + 8, n - 8, self.motif, 0.75, sparse=True) if n > 16 else None
                for m in marks:
                    if m > b0: self.fill(m); self.put(S.drum("crash"), m * B, "drums", -0.3, 0.45, 0.2)
                self.fill(b1)
            elif kind == "question":
                self.put(S.drum("impact"), b0 * B, "drums", 0, 0.7, 0.4); mask(b0, b1, 0.35, 0.35)
                _, notes = self.chord_at(self.lift, 0)
                for m in notes: self.put(S.note("pad", m, n * B), b0 * B, "music", 0, 1.4, 0.5)
                self.put(S.note(self.P["lead"], self.key + 12 + 7, B), b0 * B, "music", 0.2, 0.7, 0.6)
                self.put(S.riser(2 * B), (b1 - 2) * B, "music", 0, 0.6, 0.2); self.roll(b1, 2, 0.7)
            elif kind == "example":
                self.put(S.drum("crash"), b0 * B, "drums", 0.3, 0.7, 0.3)
                for gb, lb, bl in bars:
                    self.drums_bar(gb, 3, bar_beats=bl); self.bass_bar(gb, lb, self.lift, 1.0, bar_beats=bl)
                    self.chords_bar(gb, lb, self.lift, 0.85, bl); self.pad_bar(gb, lb, self.lift, 0.5, bl)
                self.melody(b0, n, self.counter, 0.7)
                for m in marks: self.put(S.drum("whoosh"), m * B - 0.25, "music", 0.4, 0.6)
            elif kind == "warn":
                mask(b0, b1, 0.6, 0.6); self.put(S.drum("impact"), b0 * B, "drums", 0, 0.8, 0.4)
                for gb, lb, bl in bars:
                    self.drums_bar(gb, 2, half=True, bar_beats=bl); self.bass_bar(gb, lb, self.tense, 0.85, pedal=True, bar_beats=bl)
                    self.pad_bar(gb, lb, self.tense, 0.9, bl); self.chords_bar(gb, lb, self.tense, 0.5, bl, sparse=True)
                for m in marks: self.put(S.drum("whoosh"), m * B - 0.25, "music", -0.4, 0.6)
                self.put(S.downlifter(2 * B), (b1 - 2) * B, "music", 0, 0.7, 0.3)
            elif kind == "takeaway":
                mask(b0, b1, 0.5, 0.75)
                for gb, lb, bl in bars:
                    self.pad_bar(gb, lb, self.prog, 0.8, bl); self.chords_bar(gb, lb, self.prog, 0.35, bl, sparse=True)
                    if lb >= 8: self.drums_bar(gb, 1, bar_beats=bl)
                self.melody(b0, n - 4, self.motif, 0.45, octave=-12 if self.P["lead"] == "lead" else 0)
                self.put(S.riser(4 * B), (b1 - 4) * B, "music", 0, 0.9, 0.3); self.roll(b1, 4, 0.9)
                self.cut(b1 - 0.5, b1)
        return self.mix(lp_mask)

    def cut(self, b0, b1):
        self.cuts = getattr(self, "cuts", []) + [(b0, b1)]

    def mix(self, lp_mask):
        B = self.B; n = self.n
        duck = np.ones(n); dl = int(0.24 * SR); dk = self.P["duck"]
        for t in self.kicks:
            s = int(t * SR); e = min(n, s + dl)
            if s < n: duck[s:e] = np.minimum(duck[s:e], dk + (1 - dk) * np.linspace(0, 1, e - s) ** 0.7)
        mus = self.music * duck[:, None]
        if (lp_mask < 1).any():
            m = np.convolve(lp_mask, np.ones(2000) / 2000, "same")[:, None]
            mus = mus * m + np.stack([lp(mus[:, 0], 650), lp(mus[:, 1], 650)], 1) * (1 - m)
        # reverb
        t = tt(2.4); rng = np.random.default_rng(7)
        ir = np.stack([lp(rng.standard_normal(len(t)), 5000) * np.exp(-t * 2.6) for _ in range(2)], 1); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
        snd = self.send * duck[:, None] + self.dsend
        wet = np.stack([fftconvolve(snd[:, c], ir[:, c])[:n] for c in range(2)], 1) * 0.6
        self.levels = {k: float(np.sqrt((v ** 2).mean())) for k, v in (("music", mus), ("drums", self.drums), ("wet", wet))}
        out = mus + self.drums + wet
        out = np.stack([hp(out[:, c], 30) for c in range(2)], 1)
        for b0, b1 in getattr(self, "cuts", []):
            s, e = int(b0 * B * SR), int(b1 * B * SR); g = np.ones(n); fade = int(0.02 * SR)
            g[s:e] = 0; g[s - fade:s] = np.linspace(1, 0, fade); out *= g[:, None]
        out *= 0.17 / np.sqrt((out ** 2).mean()); out = np.tanh(out * 1.3) / 1.3; out /= np.abs(out).max() / 0.88
        f = int(1.8 * SR); end = int(self.total * B * SR)
        out[end - f:end] *= np.linspace(1, 0, f)[:, None]; out[end:] = 0
        return out


def write(path, out):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())


def demo_sections():
    """Section layout of examples/spec.json (for testing the music without the video)."""
    return [("hook", 0, 16), ("intro", 16, 24), ("demo", 24, 70, [24, 32, 40, 50, 60]), ("question", 70, 76),
            ("example", 76, 94, [77, 82, 87]), ("warn", 94, 116, [94, 97, 101, 105, 109]), ("takeaway", 116, 132), ("end", 132, 156)], 156


if __name__ == "__main__":
    out = sys.argv[1]; cfg = {}
    if len(sys.argv) > 2: cfg["style"] = sys.argv[2]
    if len(sys.argv) > 3: cfg["seed"] = int(sys.argv[3])
    P = pick(cfg); secs, tot = demo_sections(); song = Song(P)
    write(out, song.render(secs, tot)); print(song.levels, P["style"], P["bpm"], "bpm", f"{tot * 60 / P['bpm']:.1f}s")
