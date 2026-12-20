"""Cinematic text engine: Pillow + numpy. Every frame is a pure function of time.

Rule that drives everything: `at` is the LANDING time, the moment a word is fully
readable and its sound hits. Entrances start BEFORE `at`. Never start them on it.
"""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FONTS = Path(__file__).resolve().parent.parent / "fonts"

THEMES = {
    # hero / voice / support are text fills; accent is the one loud color; glow tints the bloom.
    "cobalt": dict(hero="#F4F6FA", voice="#EDEFF2", support="#DCE2F0", accent="#E7C894", accent2="#7E9BFF",
                   glow="#2F5BFF", sky=("#04060C", "#0B1230", "#2450E0"), light="#DDE6FF", ink="#04060B"),
    "ember": dict(hero="#FFF8EC", voice="#FFF3DC", support="#F2E6D4", accent="#FFC45C", accent2="#FF9500",
                  glow="#FF8A1E", sky=("#08060F", "#2A1638", "#E07A1E"), light="#FFE2B0", ink="#060409"),
}

# role: font file, cap-height target comes from size, tracking in em, gradient (top to bottom multiplier)
ROLES = {
    "hero": dict(font="Anton-Regular.woff2", size=300, track=0.0, shade=0.80),
    "title": dict(font="Anton-Regular.woff2", size=176, track=0.01, shade=0.82),
    "voice": dict(font="Cinzel-SemiBold.ttf", size=92, track=0.04, shade=0.90),
    "support": dict(font="DMSans-latin-variable.woff2", size=58, track=0.0, shade=1.0, weight=600),
    "numeral": dict(font="Anton-Regular.woff2", size=1250, track=0.0, shade=0.62),
}


# ---------- easing ----------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(t, a, b):
    """Progress 0..1 of t between a and b."""
    return clamp((t - a) / (b - a)) if b > a else float(t >= b)


def expo_out(p):
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)


def expo_in(p):
    return 0.0 if p <= 0 else 2 ** (10 * p - 10)


def cubic_in_out(p):
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def settle(dt, amount, freq=5.0, decay=14.0):
    """Damped ring after an impact. dt = seconds since landing."""
    return 0.0 if dt < 0 else amount * math.exp(-decay * dt) * math.cos(2 * math.pi * freq * dt)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def rnd(i):
    v = math.sin(i * 12.9898 + 78.233) * 43758.5453
    return v - math.floor(v)


# ---------- text sprites ----------
@lru_cache(64)
def font(role, size):
    r = ROLES[role]
    f = ImageFont.truetype(str(FONTS / r["font"]), int(size))
    if "weight" in r:
        f.set_variation_by_axes([r["weight"]])
    return f


def advances(text, role, size, track):
    """Pen x of every glyph, kerning included, and the total ink-ish width."""
    f = font(role, size)
    xs = [f.getlength(text[:i + 1]) - f.getlength(text[i]) + i * track * size for i in range(len(text))]
    return xs, (f.getlength(text) + max(0, len(text) - 1) * track * size)


@lru_cache(256)
def sprite(text, role, size, track):
    """Alpha of a whole line. Returns (alpha L image, pad, baseline y inside it).
    All glyphs share ONE baseline (anchor 'ls'), so J, Q, commas and quotes never lift a word."""
    f = font(role, size)
    xs, w = advances(text, role, size, track)
    asc, desc = int(size * 1.12), int(size * 0.34)
    pad = int(size * 0.25) + 8
    im = Image.new("L", (int(w) + 2 * pad, asc + desc + 2 * pad), 0)
    d = ImageDraw.Draw(im)
    for ch, x in zip(text, xs):
        d.text((pad + x, pad + asc), ch, font=f, fill=255, anchor="ls")
    return im, pad, pad + asc


@lru_cache(256)
def cap_height(role, size):
    return -font(role, size).getbbox("H", anchor="ls")[1]


@lru_cache(128)
def blurred(text, role, size, track, r):
    im, pad, base = sprite(text, role, size, track)
    if r <= 0:
        return im, pad, base
    e = int(r * 3)
    big = Image.new("L", (im.width + 2 * e, im.height + 2 * e), 0)
    big.paste(im, (e, e))
    return big.filter(ImageFilter.GaussianBlur(r)), pad + e, base + e


class Layer:
    """Premultiplied RGB + alpha, float32."""

    def __init__(self):
        self.p = np.zeros((H, W, 3), np.float32)
        self.a = np.zeros((H, W), np.float32)

    def over(self, y0, y1, x0, x1, p, a):
        k = 1 - a
        self.p[y0:y1, x0:x1] = p + self.p[y0:y1, x0:x1] * k[..., None]
        self.a[y0:y1, x0:x1] = a + self.a[y0:y1, x0:x1] * k


class Draw:
    """One positioned copy of a line at one instant. cx = center x, y = baseline."""

    def __init__(self, text, role, size, track, cx, y, scale=1.0, op=1.0, blur=0.0, color=None, clip=None,
                 anchor_x=None, shift=0.0, glint=None, erode=None):
        self.__dict__.update(locals())


def _warp(d: Draw):
    """Sub-pixel affine placement, so slow drifts never jitter by whole pixels."""
    im, pad, base = blurred(d.text, d.role, d.size, d.track, round(d.blur))
    s = d.scale
    w = im.width * s
    left = d.cx - w / 2 + d.shift
    # scale around the middle of the cap height, not the baseline
    mid = cap_height(d.role, d.size) / 2
    top = d.y - mid - (base - mid) * s
    x0, y0 = max(0, math.floor(left)), max(0, math.floor(top))
    x1, y1 = min(W, math.ceil(left + w)), min(H, math.ceil(top + im.height * s))
    if x1 <= x0 or y1 <= y0:
        return None
    reg = im.transform((x1 - x0, y1 - y0), Image.AFFINE,
                       (1 / s, 0, (x0 - left) / s, 0, 1 / s, (y0 - top) / s), Image.BICUBIC)
    a = np.asarray(reg, np.float32) / 255 * d.op
    if d.clip is not None:  # soft-edged horizontal band (y0, y1) the text is visible in
        yy = np.arange(y0, y1, dtype=np.float32)
        a = a * (np.clip((yy - d.clip[0]) / 14, 0, 1) * np.clip((d.clip[1] - yy) / 14, 0, 1))[:, None]
    return x0, y0, x1, y1, a


def paint(layer: Layer, subs, theme, out_alpha=None):
    """Average a list of sub-frame Draw lists (motion blur) and composite the result once."""
    acc, n = {}, len(subs)
    boxes = []
    for s in subs:
        for d in s:
            if d.op > 0.003:
                r = _warp(d)
                if r:
                    boxes.append((r, d))
    if not boxes:
        return
    x0 = min(b[0][0] for b in boxes); y0 = min(b[0][1] for b in boxes)
    x1 = max(b[0][2] for b in boxes); y1 = max(b[0][3] for b in boxes)
    p = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
    A = np.zeros((y1 - y0, x1 - x0), np.float32)
    for (bx0, by0, bx1, by1, a), d in boxes:
        a = a / n
        name, ch = d.color if isinstance(d.color, tuple) else (d.color, None)
        col = rgb(theme.get(name, name))
        if ch is not None:                                      # chromatic split: one channel only
            col = col * 3 * np.eye(3, dtype=np.float32)[ch]
        cap = cap_height(d.role, d.size) * d.scale
        yy = np.arange(by0, by1, dtype=np.float32)
        g = np.clip((yy - (d.y - cap)) / max(cap, 1), 0, 1)
        shade = 1 - (1 - ROLES[d.role]["shade"]) * g            # lit from above
        fill = col[None, None] * shade[:, None, None]
        if name == "accent":                                    # metal: bright top edge, dark belly, bounce at the foot
            metal = 1.12 - .62 * np.clip((g - .30) / .28, 0, 1) + .34 * np.clip((g - .62) / .38, 0, 1)
            fill = col[None, None] * metal[:, None, None] + (np.clip(.35 - g, 0, 1) * .55)[:, None, None]
        if d.glint is not None:                                 # specular band sliding along the line
            xx = np.arange(bx0, bx1, dtype=np.float32)
            u = xx[None] + (yy[:, None] - d.y) * 0.35
            band = np.exp(-((u - d.glint) / 46) ** 2)
            fill = fill + band[..., None] * 0.85
        if d.erode is not None:                                 # burn away left to right
            front = d.erode
            nz = noise_tile()[by0 % 600:by0 % 600 + (by1 - by0), bx0 % 600:bx0 % 600 + (bx1 - bx0)]
            xx = np.arange(bx0, bx1, dtype=np.float32)
            m = (xx[None] - front) / 150 + (nz - 0.5) * 1.6
            edge = np.exp(-(m * 4) ** 2)
            a = a * np.clip(m * 6 + 0.5, 0, 1)
            fill = fill * (1 - edge[..., None]) + rgb(theme["accent"]) * 1.9 * edge[..., None]
        sl = (slice(by0 - y0, by1 - y0), slice(bx0 - x0, bx1 - x0))
        p[sl] += fill * a[..., None]
        A[sl] += a
    np.clip(A, 0, 1, out=A)
    layer.over(y0, y1, x0, x1, p, A)


@lru_cache(1)
def noise_tile():
    r = np.random.default_rng(4)
    out = np.zeros((2700, 2700), np.float32)
    for s, k in ((24, .5), (60, .3), (160, .2)):
        n = Image.fromarray((r.random((2700 // s + 2,) * 2) * 255).astype(np.uint8)).resize((2700, 2700), Image.BICUBIC)
        out += np.asarray(n, np.float32) / 255 * k
    return out


# ---------- text effects. Each returns the Draw list for local time t ----------
# it = one text item from the reel file, already normalised by render.py

def _base(it, **k):
    b = dict(text=it["text"], role=it["role"], size=it["size"], track=it["track"], cx=it["x"], y=it["y"], color=it["color"])
    b.update(k)
    return b


def hold_scale(it, t):
    """Text never freezes: 1.2% growth per second while it holds."""
    return 1 + 0.012 * max(0, t - it["at"])


def fx_slam(it, t):
    """SLAM: falls from 2.4x, accelerating, lands on the frame, compresses 5%, rings out."""
    L = 0.21
    p = seg(t, it["at"] - L, it["at"])
    if p <= 0:
        return []
    s = 1 + 1.4 * (1 - p ** 3) if p < 1 else hold_scale(it, t) - settle(t - it["at"], 0.05)
    return [Draw(**_base(it, scale=s, op=clamp(p * 2.2)))]


def fx_rise(it, t):
    """RISE: words climb out of a hard line at their own baseline, 70 ms apart."""
    words, out = it["text"].split(" "), []
    f = font(it["role"], it["size"])
    xs, total = advances(it["text"], it["role"], it["size"], it["track"])
    cap, i = cap_height(it["role"], it["size"]), 0
    n = len(words)
    for k, w in enumerate(words):
        end = it["at"] - (n - 1 - k) * 0.07          # the LAST word lands on `at`
        p = seg(t, end - 0.29, end + 0.17)           # expo_out is 99% home at `end`
        ww = advances(w, it["role"], it["size"], it["track"])[1]
        s = hold_scale(it, t)
        cx = it["x"] + (xs[i] + ww / 2 - total / 2) * s
        if p > 0:
            dy = (1 - expo_out(p)) * cap * 1.5
            settled = p >= 1
            out.append(Draw(w, it["role"], it["size"], it["track"], cx, it["y"] + dy, s, 1.0, 0, it["color"],
                            None if settled else (it["y"] - cap * 1.6, it["y"] + it["size"] * 0.10)))
        i += len(w) + 1
    return out


def fx_track(it, t):
    """TRACK-IN: wide, blurred letters drift together and sharpen, center letters first."""
    L = 0.75
    if t < it["at"] - L:
        return []
    size, role, out = it["size"], it["role"], []
    q = seg(t, it["at"] - L, it["at"] + 0.45)
    extra = 0.42 * (1 - expo_out(q))
    xs, total = advances(it["text"], role, size, it["track"] + extra)
    mid = (len(it["text"]) - 1) / 2
    for i, ch in enumerate(it["text"]):
        if ch == " ":
            continue
        d = abs(i - mid) / max(mid, 1) * 0.22
        p = seg(t, it["at"] - L + d, it["at"] - 0.12 + d * 0.5)
        if p <= 0:
            continue
        gw = font(role, size).getlength(ch)
        s = hold_scale(it, t)
        out.append(Draw(ch, role, size, 0.0, it["x"] + (xs[i] + gw / 2 - total / 2) * s, it["y"], s,
                        expo_out(p) if p < 1 else 1, 14 * (1 - cubic_in_out(p)), it["color"]))
    return out


def fx_focus(it, t):
    """FOCUS PULL: lens racks from 26 px blur to sharp, with a red/blue split that closes."""
    L = 0.5
    p = seg(t, it["at"] - L, it["at"])
    if p <= 0:
        return []
    e = cubic_in_out(p)
    s = (1.14 - 0.14 * e) * hold_scale(it, t)
    if p >= 1:
        return [Draw(**_base(it, scale=s))]
    split, o, b = 16 * (1 - e), clamp(p * 1.8), 26 * (1 - e)
    # one copy per color channel, each a third of the opacity: they add back up to the exact text color
    return [Draw(**_base(it, scale=s, op=o / 3, blur=b, shift=k * split, color=(it["color"], ch)))
            for ch, k in enumerate((-1, 0, 1))]


def fx_roll(it, t):
    """SLOT ROLL: one slot, several words; each new word knocks the last one up and out."""
    out, cap = [], cap_height(it["role"], it["size"])
    pitch, L = cap * 1.55, 0.19
    items = it["items"]
    clip = (it["y"] - cap * 1.42, it["y"] + cap * 0.40)
    for k, (word, at) in enumerate(items):
        pin = seg(t, at - L, at)
        pout = seg(t, items[k + 1][1] - L, items[k + 1][1]) if k + 1 < len(items) else 0.0
        if pin <= 0 or pout >= 1:
            continue
        e = lambda p: 1 - (1 - p) ** 2.2
        y = it["y"] + pitch * (1 - e(pin)) - pitch * e(pout) - settle(t - at, cap * 0.05, 6, 16) * (pin >= 1)
        size = it["sizes"][k]
        moving = pin < 1 or pout > 0
        out.append(Draw(word, it["role"], size, it["track"], it["x"], y, hold_scale(dict(at=at), t), 1.0, 0, it["color"],
                        clip if moving else None))
    return out


def fx_behind(it, t):
    """BEHIND: a giant numeral that rises behind the subject. render.py masks it with the plate matte."""
    p = expo_out(seg(t, it["at"] - 0.6, it["at"] + 0.5)) if it["at"] > 0 else 1
    s = 0.96 + 0.04 * p + 0.022 * max(0, t - it["at"])
    return [Draw(**_base(it, scale=s, y=it["y"] + 190 * (1 - p), op=p * it.get("opacity", 1)))]


def fx_cut(it, t):
    """CUT: on screen at full size from frame one. Use for frame 0 and hard rhythmic swaps."""
    return [Draw(**_base(it, scale=hold_scale(it, t)))] if t >= it["at"] - 1e-6 else []


FX = {k[3:]: v for k, v in globals().items() if k.startswith("fx_")}
IMPACT = {"slam": 1.0, "roll": 0.35}   # how hard each effect kicks camera, flash and sub


def landings(it):
    """Every landing time an item produces (sound and picture both read this)."""
    return [a for _, a in it["items"]] if it["fx"] == "roll" else [it["at"]]


def width_of(it, text=None, size=None):
    return advances(text or it["text"], it["role"], size or it["size"], it["track"])[1]


def apply_exit(it, t, draws):
    """Exits are faster than entrances. `out` = the moment the text is gone."""
    o, ex = it["out"], it["exit"]
    if t >= o:
        return []
    if ex == "cut":
        return draws
    if ex == "whip":                                  # 0.17 s, accelerating up and away
        p = seg(t, o - 0.17, o)
        for d in draws:
            d.y -= 520 * p ** 3
            d.op *= 1 - p ** 2
            if p > 0:
                d.clip = None
    elif ex == "push":                                # 0.21 s, flies through the lens
        p = seg(t, o - 0.21, o)
        for d in draws:
            d.cx = W / 2 + (d.cx - W / 2) * (1 + 1.6 * p ** 3)
            d.scale *= 1 + 1.6 * p ** 3
            d.op *= 1 - p
    elif ex == "embers":                              # 0.8 s, burns left to right
        p = seg(t, o - 0.8, o)
        if p > 0:
            w = width_of(it) + 400
            for d in draws:
                d.erode = it["x"] - w / 2 + w * p * 1.12
    return draws


def ember_particles(it, t, theme):
    """Sparks shed by the `embers` exit. Returns (x, y, radius, strength) rows."""
    if it["exit"] != "embers" or not (it["out"] - 0.8 < t < it["out"] + 0.7):
        return []
    w, cap, rows = width_of(it), cap_height(it["role"], it["size"]), []
    for i in range(260):
        u = rnd(i)
        born = it["out"] - 0.8 + 0.72 * u + 0.08 * rnd(i + 900)
        age, life = t - born, 0.35 + 0.5 * rnd(i + 300)
        if 0 < age < life:
            x = it["x"] - w / 2 + w * u + age * (40 + 190 * rnd(i + 500)) + 10 * math.sin(age * 9 + i)
            y = it["y"] - cap * rnd(i + 700) - age * (60 + 260 * rnd(i + 100))
            rows.append((x, y, 1.4 + 2.6 * rnd(i + 50), (1 - age / life) ** 1.5))
    return rows
