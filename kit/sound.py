"""Sound design made from scratch with numpy (no samples, nothing to license).
Every cue's PEAK sits on the landing frame: risers end on it, hits start on it."""
import numpy as np

SR = 48000


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)


def lowpass(x, fc):
    """Zero-phase FFT low-pass, 12 dB/oct style."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** 4) ** .5, len(x))


def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * ((f / lo) ** 2 / (1 + (f / lo) ** 2)) / (1 + (f / hi) ** 4) ** .5, len(x))


def sub_hit(rng):
    """Cinematic hit: sine falling 95 to 38 Hz, plus a 30 ms crack so phones can hear it."""
    n = int(1.1 * SR); t = np.arange(n) / SR
    f = 38 + 57 * np.exp(-t * 16)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .003, .28)
    knock = np.sin(2 * np.pi * np.cumsum(170 + 260 * np.exp(-t * 45)) / SR) * env(n, .001, .055) * .55
    crack = band(rng.standard_normal(n), 900, 6000) * env(n, .0008, .022) * .5
    return np.tanh(1.5 * body) * .8 + knock + crack


def thump(rng):
    n = int(.3 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * np.cumsum(75 + 130 * np.exp(-t * 40)) / SR) * env(n, .002, .07)
            + band(rng.standard_normal(n), 1500, 7000) * env(n, .0008, .012) * .25)


def whoosh(rng, dur=.42):
    """Air that PEAKS at the end. Place it so the end is the landing."""
    n, tail = int(dur * SR), int(.14 * SR)
    x, out = rng.standard_normal(n + tail), np.zeros(n + tail)
    for k, (lo, hi) in enumerate(((250, 900), (700, 2600), (2200, 8000))):   # opens upward
        p = np.clip(np.arange(n + tail) / n, 0, 1) ** (2 + k * 1.6)
        out += band(x, lo, hi) * p * (1.0, .8, .5)[k]
    out[n:] *= np.exp(-np.arange(tail) / SR / .03)
    return out * .55, n


def riser(rng, dur):
    n = int(dur * SR); t = np.arange(n) / SR; p = t / dur
    tone = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (p * 2)) / SR) * .25
    return (band(rng.standard_normal(n), 500, 7000) * .4 + tone) * p ** 2.5, n


def tick(rng, f):
    n = int(.09 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, .001, .016) * .5 + band(rng.standard_normal(n), 3000, 9000) * env(n, .0005, .006) * .3


def shimmer(root=440):
    n = int(1.8 * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * root * m * t + i) * env(n, .02 + .03 * i, .55) * a
               for i, (m, a) in enumerate(((1, .5), (1.5, .35), (2, .3), (3, .16), (4.01, .1)))) * .35


def mix(cues, duration, shots, beat, seed=7, own=(), files=None, bed_file=None):
    """cues: [(time, name)]. own: [(time, stereo, kind)] clips that bring their own sound; kind "card" or "voice".
    files: {cue name: stereo array, or None for silence} replaces the made-up sounds. bed_file: stereo array, looped. Returns stereo float array."""
    rng, n = np.random.default_rng(seed), int(round(duration * SR))
    fx, bed, duck = np.zeros((n, 2)), np.zeros((n, 2)), np.ones(n)
    tt = np.arange(n) / SR

    def add(sig, at, gain, pan=0.0):
        i = int(round(at * SR)); s = max(0, -i); i = max(0, i)
        m = min(len(sig) - s, n - i)
        if m > 0:
            fx[i:i + m, 0] += sig[s:s + m] * gain * (1 - max(0, pan))
            fx[i:i + m, 1] += sig[s:s + m] * gain * (1 + min(0, pan))

    files = files or {}
    for k, (at, name) in enumerate(sorted(cues)):
        pan = .25 * (-1) ** k
        if name in files:
            x = files[name]
            if x is None:
                continue                       # this sound is banned for the brand: stay silent
            m = np.abs(x).max(1)
            # swells end on the landing; everything else STARTS on it (attack = first sample over 30% of the peak)
            if name in ("whoosh", "riser"):
                off = int(np.argmax(m))
            else:   # the landing = the biggest jump in loudness in the file. Some brand hits swell for
                    # a second and land at the end: the landing is that jump, not the first sound.
                c, w = np.cumsum(np.r_[0, m ** 2]), int(.02 * SR)
                j = np.arange(w, len(m) - w, 24)
                off = int(j[np.argmax((c[j + w] - c[j]) - (c[j] - c[j - w]))]) if len(j) else 0
                pre = int(.6 * SR)                 # keep at most 0.6 s of swell, faded in, so it never smears the beat before
                if off > pre:
                    x = x[off - pre:].copy(); off = pre
                    f = int(.15 * SR); x[:f] *= np.linspace(0, 1, f)[:, None]
            g = {"hit": .95, "thump": .6, "whoosh": .5, "tick": .3, "shimmer": .45, "riser": .5}.get(name, .5) / max(m.max(), 1e-6)
            i0 = int(round(at * SR)) - off
            s0 = max(0, -i0); i1 = max(0, i0); mm = min(len(x) - s0, n - i1)
            if mm > 0:
                fx[i1:i1 + mm] += x[s0:s0 + mm] * g
            if name == "hit":
                i = int(at * SR); mm = min(n - i, int(.5 * SR))
                if mm > 0:
                    duck[i:i + mm] = np.minimum(duck[i:i + mm], 1 - .75 * np.exp(-np.arange(mm) / SR / .16))
            continue
        if name == "hit":
            add(sub_hit(rng), at, .95)
            w, e = whoosh(rng, .34); add(w, at - e / SR, .38, pan)
            i = int(at * SR); m = min(n - i, int(.5 * SR))
            if m > 0:
                duck[i:i + m] = np.minimum(duck[i:i + m], 1 - .75 * np.exp(-np.arange(m) / SR / .16))
        elif name == "thump":
            add(thump(rng), at, .6)
            w, e = whoosh(rng, .19); add(w, at - e / SR, .30, pan)
        elif name == "whoosh":
            w, e = whoosh(rng); add(w, at - e / SR, .5, pan)
        elif name == "tick":
            add(tick(rng, 900 * 2 ** ((k % 4) * 2 / 12)), at, .26, pan)
        elif name == "shimmer":
            add(shimmer(), at, .42)
        elif name == "riser":
            r, e = riser(rng, 1.4); add(r, at - e / SR, .5)
    # bed: warm fifth, pulse on the beat, darker in `storm`
    level = np.ones(n)
    for a, b, kind in shots:
        level[int(a * SR):int(b * SR)] = {"storm": .45, "end": .7}.get(kind, 1.0)
    for at, clip, kind in own:     # card: the bed steps aside, then returns under the hold. voice: bed 12 dB down
        level[int(at * SR):int(at * SR) + max(0, len(clip) - int(.4 * SR) * (kind == "card"))] = .25 * (kind == "voice")
    level = lowpass(np.r_[np.full(SR, level[0]), level, np.full(SR, level[-1])], 3)[SR:SR + n]
    pulse = .55 + .45 * np.exp(-((tt % beat) / .16))
    for ch, det in enumerate((.997, 1.003)):
        pad = sum(np.sin(2 * np.pi * f * det * tt + f) * a * (.8 + .2 * np.sin(tt * .7 + f))
                  for f, a in ((55, .5), (110, .55), (164.8, .34), (220, .26), (329.6, .14), (440, .07)))
        air = band(rng.standard_normal(n), 2000, 6000) * .035
        bed[:, ch] = (pad * pulse * .16 + air * .5) * level
    if bed_file is not None and len(bed_file):
        loop = np.resize(bed_file, (n, 2)) if len(bed_file) < n else bed_file[:n]
        bed = loop * (.09 / max(np.sqrt((loop ** 2).mean()), 1e-6)) * level[:, None]
    out = bed * duck[:, None] + fx
    for at, clip, kind in own:
        i = int(at * SR); clip = clip[:n - i].copy()
        if not len(clip) or not np.abs(clip).max():
            continue
        clip *= (.16 if kind == "card" else .22) / np.sqrt((clip ** 2).mean())   # a voice sits on top of the mix
        f = min(len(clip), int((.5 if kind == "card" else .02) * SR)); clip[-f:] *= np.linspace(1, 0, f)[:, None]
        clip[:f] *= np.linspace(0, 1, f)[:, None] if kind == "voice" else 1
        out[i:i + len(clip)] += clip
    out[-int(.25 * SR):] *= np.linspace(1, 0, int(.25 * SR))[:, None] ** .5
    return np.tanh(out * .9)
