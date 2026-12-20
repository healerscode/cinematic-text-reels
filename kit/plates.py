"""Backgrounds. Real reels use your own footage: {"video": "shot1.mp4"}.
The built-in plates are code-drawn stand-ins so this repo renders with no media at all.

plate(...) returns (rgb float HxWx3, matte float HxW or None). matte = the subject in front,
used by the `behind` effect.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from motion import H, W, clamp, noise_tile, rgb, rnd

hw, hh = W // 2, H // 2
YY, XX = np.mgrid[0:hh, 0:hw].astype(np.float32)


def glow(cx, cy, r, p=2.0):
    d = np.hypot(XX - cx / 2, YY - cy / 2) / (r / 2)
    return np.exp(-(d ** p))


def up(a):
    """Half-res float image to full res."""
    if a.ndim == 2:
        return np.asarray(Image.fromarray(a.astype(np.float32)).resize((W, H), Image.BILINEAR))
    return np.stack([up(a[..., i]) for i in range(3)], -1)


def clouds(t, sx, sy, z=3.0):
    """Drifting fog. Sub-pixel crop of one noise tile, scaled up so the shapes are large and soft."""
    ox, oy, k = 300 + t * sx / z, 300 + t * sy / z, 1 / z
    im = noise_image().transform((hw, hh), Image.AFFINE, (k, 0, ox, 0, k, oy), Image.BICUBIC)
    return np.clip((np.asarray(im, np.float32) - .28) / .44, 0, 1)


@lru_cache(1)
def noise_image():
    return Image.fromarray(noise_tile())


@lru_cache(8)
def ridge(seed, base, rough, peak):
    """Jagged mountain silhouette with a peak at the center, drawn at 2x for clean edges."""
    pts = []
    for i in range(0, 121):
        u = i / 120
        y = base - peak * max(0, 1 - abs(u - .5) * 3.1) ** 1.25
        y += sum(math.sin(u * f * 6.283 + seed * f) * rough / f ** .8 for f in (3, 7, 13, 29, 53))
        pts.append((u * (W + 160) * 2, y * 2))
    im = Image.new("L", ((W + 160) * 2, H * 2), 0)
    ImageDraw.Draw(im).polygon(pts + [((W + 160) * 2, H * 2), (0, H * 2)], fill=255)
    return np.asarray(im.resize((W + 160, H), Image.LANCZOS), np.float32) / 255


@lru_cache(4)
def geometry(kind):
    """Line art on a 1400 px square: 'flower' (19 circles) or 'rings'."""
    S = 1400
    im = Image.new("L", (S * 2, S * 2), 0)
    d = ImageDraw.Draw(im)
    c, r = S, 400
    def circ(x, y, rad, w=4):
        d.ellipse((x - rad, y - rad, x + rad, y + rad), outline=255, width=w)
    if kind == "flower":
        for q in range(-2, 3):
            for s in range(-2, 3):
                if abs(q + s) <= 2:
                    circ(c + r * (q + s / 2), c + r * s * math.sqrt(3) / 2, r)
        circ(c, c, r * 3, 5)
    else:
        for k in range(1, 7):
            circ(c, c, 210 * k, 3)
        for k in range(24):
            a = math.pi * k / 12
            d.line((c + 420 * math.cos(a), c + 420 * math.sin(a), c + 1260 * math.cos(a), c + 1260 * math.sin(a)), fill=120, width=2)
    return im.resize((S, S), Image.LANCZOS)


def place_geometry(kind, cx, cy, scale, rot, blur=0):
    g = geometry(kind)
    a = math.radians(rot)
    k, c, s = 1 / scale / 1, math.cos(a), math.sin(a)
    m = (k * 2 * c, k * 2 * s, 700 - k * (c * cx + s * cy), -k * 2 * s, k * 2 * c, 700 - k * (-s * cx + c * cy))
    im = g.transform((hw, hh), Image.AFFINE, m, Image.BILINEAR)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im, np.float32) / 255


def particles(img, t, color, n=60, rise=40, seed=0, size=2.2):
    """Two depths: far small sparks and a few large soft ones near the lens."""
    for i in range(n):
        near = i % 12 == 0
        sp = rise * (0.4 + rnd(i + seed)) * (3 if near else 1)
        x = rnd(i + seed + 11) * hw + 8 * math.sin(t * .8 + i)
        y = (rnd(i + seed + 23) * hh - t * sp / 2) % hh
        r = size * (5 if near else .5 + rnd(i + 31))
        k = (0.10 if near else 0.85) * (0.55 + 0.45 * math.sin(t * 3 + i * 1.7))
        x0, x1, y0, y1 = int(max(0, x - 3 * r)), int(min(hw, x + 3 * r + 1)), int(max(0, y - 3 * r)), int(min(hh, y + 3 * r + 1))
        if x1 > x0 and y1 > y0:
            g = np.exp(-((XX[y0:y1, x0:x1] - x) ** 2 + (YY[y0:y1, x0:x1] - y) ** 2) / (r * r))
            img[y0:y1, x0:x1] += g[..., None] * color * k


def plate(kind, t, dur, th):
    """t = seconds since this shot started. Every plate keeps a slow push-in: never a still frame."""
    lo, mid, hot = (rgb(c) for c in th["sky"])
    light, z = rgb(th["light"]), 1 + 0.035 * t
    v = YY[..., None] / hh
    img = lo * (1 - v) + mid * v * 0.9
    matte = None
    c = clouds(t, 14, 4)[..., None]
    if kind == "summit":                       # light source low behind a peak
        img = img * (0.55 + 0.9 * c)
        img += glow(540, 1010, 560)[..., None] * hot * 0.62 + glow(540, 1010, 230)[..., None] * light * 0.95
        img += (place_geometry("rings", 540, 900, 1.15 * z, t * 2)[..., None] * light) * 0.16
        particles(img, t, light, 50, 50)
        img = up(img)
        for seed, base, rough, peak, shade in ((1.3, 1430, 34, 130, .34), (4.1, 1560, 26, 430, .0)):
            m = ridge(seed, base, rough, peak)
            off = 80 + 10 * math.sin(t * .4) * (1 if shade else 2)
            m = m[:, int(off):int(off) + W]
            fog = (mid * 1.1 + hot * .10) * shade
            img = img * (1 - m[..., None]) + (fog + rgb(th["ink"])) * m[..., None]
            matte = m if matte is None else np.maximum(matte * .0, m)
        return img, matte
    if kind == "road":                         # light running to a vanishing point
        hor = 400
        dy = np.maximum(YY - hor / 1, 0.0)
        depth = 60 / (dy + 6)
        wob = np.sin(depth * 9 + t * 1.6) * .28 + np.sin(depth * 23 - t) * .08
        px = (XX - hw / 2) / (dy + 10)
        core = np.exp(-((px - wob * .6) / .05) ** 2) * (dy > 0)
        wide = np.exp(-((px - wob * .6) / .30) ** 2) * (dy > 0)
        flow = .65 + .35 * np.sin(depth * 60 + t * 12)
        img = img * (.4 + .9 * c)
        img += glow(540, hor * 2, 520)[..., None] * hot * .8 + glow(540, hor * 2, 150)[..., None] * light * .6
        img += wide[..., None] * hot * .55 + (core * flow)[..., None] * light * 1.1
        particles(img, t, light, 70, 130, 5)
    elif kind == "bloom":                      # geometry opening
        o = clamp(t / 3)
        img = img * (.5 + .7 * c)
        img += glow(540, 1150, 700)[..., None] * hot * .55 + glow(540, 1150, 170)[..., None] * light * .35
        img += (place_geometry("flower", 540, 1150, (.75 + .35 * o) * z, 8 * t, 4)[..., None] * hot) * .9
        img += (place_geometry("flower", 540, 1150, (.75 + .35 * o) * z, 8 * t)[..., None] * light) * .42
        particles(img, t, light, 60, 60, 9)
    elif kind == "storm":                      # light drained out, one cold edge
        c2 = clouds(t, 40, 10)[..., None]
        img = img * .35 + (c2 ** 2.2) * (mid * 1.6 + hot * .12 + light * .03) * (.45 + .65 * (1 - v)) + glow(900, 560, 420)[..., None] * hot * .22
        particles(img, t, light * .5, 22, -30, 3)
    elif kind == "ascend":                     # rays
        ang = np.arctan2(XX - hw / 2, np.maximum(hh * 1.02 - YY, 1))
        rays = (.5 + .5 * np.sin(ang * 34 + t * .5)) * (.5 + .5 * np.sin(ang * 13 - t * .34))
        fall = np.exp(-np.hypot(XX - hw / 2, hh - YY) / 620)
        img = img * (.5 + .8 * c) + (rays * fall)[..., None] * light * .5 + fall[..., None] * hot * .75
        img += (place_geometry("rings", 540, 1920, 1.3 * z, -t * 2)[..., None] * light) * .14
        particles(img, t, light, 90, 150, 13)
    else:                                      # 'end': calm, dark, room for the call to action
        img = img * (.5 + .4 * c) + glow(540, 760, 560)[..., None] * hot * .42
        img += (place_geometry("rings", 540, 760, .9 * z, t * 2)[..., None] * light) * .13
        particles(img, t, light, 36, 24, 21)
    return up(img), matte


def luma_matte(frame, lo, hi):
    """Subject matte for a DARK subject on a BRIGHT sky. lo..hi = luminance where it turns from subject to sky."""
    y = frame @ np.array([.2126, .7152, .0722], np.float32)
    m = np.clip((hi - y) / max(hi - lo, 1e-3), 0, 1)
    im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    return np.asarray(im, np.float32) / 255
