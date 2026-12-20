#!/usr/bin/env python3
"""Render a reel file to MP4.

  python3 kit/render.py reels/effects.json -o out/effects.mp4
  python3 kit/render.py reels/life-path-1.json -o out/lp1.mp4 --theme ember
  python3 kit/render.py reels/life-path-1.json --still 4.0 -o out/frame.png
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import motion as M
import plates as P
import sound as S

FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
R = None          # the loaded reel, one per worker process


def load(path, theme=None):
    """Fill defaults and resolve sizes so every module reads the same numbers."""
    r = json.loads(Path(path).read_text())
    r["dir"] = str(Path(path).resolve().parent)
    # brand.local.json (next to kit/, never in git) holds a brand's own sound files on this machine.
    # A reel's own "bed_file" / "sound_files" win over it.
    local = Path(__file__).resolve().parent.parent / "brand.local.json"
    if local.exists():
        b = json.loads(local.read_text())
        for k in ("bed_file", "sound_files"):
            if k in b and k not in r:
                r[k], r["_" + k + "_dir"] = b[k], str(local.parent)
    r.setdefault("fps", 24)
    r["theme"] = theme or r.get("theme", "cobalt")
    r["beat"] = 60 / r.get("bpm", 120)
    r["duration"] = r["shots"][-1]["end"]
    for it in r["text"]:
        role = M.ROLES[it.setdefault("role", "title")]
        it.setdefault("fx", "rise"); it.setdefault("exit", "whip")
        it.setdefault("x", M.W / 2); it.setdefault("track", role["track"])
        it.setdefault("color", {"numeral": "accent2", "hero": "hero", "title": "hero"}.get(it["role"], it["role"]))
        size = it.setdefault("size", role["size"])
        if it["fx"] == "roll":
            it["at"], it["text"] = it["items"][0][1], it["items"][0][0]
            it["sizes"] = [fit(it, w, size) for w, _ in it["items"]]
        elif it["role"] != "numeral":
            it["size"] = fit(it, it["text"], size)
    return r


SAFE = dict(x0=120, x1=960, y0=288, y1=1248)


def fit(it, text, size):
    """Shrink only when a line would leave the safe box. Never grow a line to fill the width."""
    w = M.width_of(it, text, size) * 1.04      # room for the hold drift
    lim = 2 * min(it["x"] - SAFE["x0"], SAFE["x1"] - it["x"])
    if w > lim:
        size = int(size * lim / w)
    return size


def shot_at(t):
    for s in R["shots"]:
        if t < s["end"] - 1e-6:
            return s
    return R["shots"][-1]


def source_frame(s, t):
    """The footage frame at time t, 0 to 1. Holds on the last frame when the clip runs out."""
    i = min(s["_count"], 1 + int((t - s["start"] + s.get("offset", 0)) * R["fps"] + 1e-6))
    return np.asarray(Image.open(Path(s["_frames"]) / f"{i:05d}.jpg").convert("RGB"), np.float32) / 255


def background(s, t, th):
    if "video" in s:
        a = source_frame(s, t)
        m = P.luma_matte(a, *s["luma_matte"]) if "luma_matte" in s else None
        return a * s.get("exposure", 0.8), m
    a, m = P.plate(s.get("plate", "end"), t - s["start"], s["end"] - s["start"], th)
    return a, m


def hblur(a, r):
    """Fast horizontal box blur (whip pan)."""
    r = int(r)
    if r < 2:
        return a
    c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r), (0, 0)), mode="edge"), axis=1, dtype=np.float64)
    return ((c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)).astype(np.float32)


def shifted(a, dx, dy, zoom=1.0):
    """Camera move with edge room: zoom in 2% so shake never shows a border."""
    z = zoom
    im = [Image.fromarray(a[..., i]).transform((M.W, M.H), Image.AFFINE,
          (1 / z, 0, M.W / 2 * (1 - 1 / z) - dx / z, 0, 1 / z, M.H / 2 * (1 - 1 / z) - dy / z), Image.BILINEAR)
          for i in range(a.shape[2])]
    return np.stack([np.asarray(i) for i in im], -1)


def impacts(t):
    """(strength, dt) for every landing in the last 0.6 s that kicks the camera."""
    out = []
    for it in R["text"]:
        k = it.get("impact", M.IMPACT.get(it["fx"], 0))
        if k:
            out += [(k, t - a) for a in M.landings(it) if 0 <= t - a < .6]
    return out


def subframes(fn, it, t, fps):
    """180 degree shutter. Moving text is averaged over up to 14 sub-frames; still text costs one."""
    def st(tt):
        return M.apply_exit(it, tt, M.FX[it["fx"]](it, tt))
    half = .5 / fps                      # the shutter opens ON the frame time and stays open half a frame,
    a, b = st(t), st(t + half)           # so the landing frame itself is always sharp
    now = a
    if not now:
        return []
    mv = 0
    if len(a) == len(b):
        for p, q in zip(a, b):
            w = M.width_of(it, p.text, p.size) / 2
            mv = max(mv, abs(p.y - q.y), abs(p.cx - q.cx), abs(p.scale - q.scale) * max(w, p.size))
    else:
        mv = 30
    n = int(M.clamp(mv / 5, 1, 14))
    return [now] if n < 2 else [st(t + half * k / n) for k in range(n)]


def frame(i):
    t = i / R["fps"]
    th, fps = M.THEMES[R["theme"]], R["fps"]
    s = shot_at(t)
    if s.get("end_card"):        # approved artwork: no grade, no grain, no bloom, no text on top
        return (source_frame(s, t) * 255 + .5).astype(np.uint8)
    bg, matte = background(s, t, th)

    # ---- transitions live on the cut: whip = 0.21 s each side, flash = light on the cut, drop = cut to dark
    idx = R["shots"].index(s)
    nxt = R["shots"][idx + 1] if idx + 1 < len(R["shots"]) else None
    W2 = .125
    if nxt and nxt.get("transition") == "whip" and nxt["start"] - t < W2:
        p = 1 - (nxt["start"] - t) / W2
        bg = np.roll(hblur(bg, 220 * p ** 2), -int(420 * p ** 3), 1)
    since, tr, dark, flash = t - s["start"], s.get("transition"), 1.0, 0.0
    if tr == "whip" and since < .2:
        p = 1 - since / .2
        bg = np.roll(hblur(bg, 220 * p ** 2), int(420 * p ** 3), 1)
    elif tr == "flash":
        flash = .9 * math.exp(-since * 11)
    elif tr == "drop":
        dark = .12 + .88 * M.cubic_in_out(M.seg(since, .1, .9))

    # ---- camera: shake decays in about 0.3 s, only on impacts
    dx = dy = kick = 0.0
    for k, dt in impacts(t):
        e = math.exp(-dt * 11)
        dx += k * 13 * e * math.sin(dt * 88); dy += k * 17 * e * math.cos(dt * 71)
        kick = max(kick, k * math.exp(-dt * 9))
    if abs(dx) + abs(dy) > .3:
        z = 1.02 + .02 * kick
        bg = shifted(bg, dx, dy, z)
        if matte is not None:
            matte = shifted(matte[..., None], dx, dy, z)[..., 0]
    bg = bg * dark

    # ---- text
    front, back, sparks = M.Layer(), M.Layer(), []
    for it in R["text"]:
        if not (min(M.landings(it)) - 1.0 <= t <= it["out"] + .8):
            continue
        sub = subframes(None, it, t, fps)
        if it.get("sweep") is not None and sub:          # SWEEP: one glint, 0.55 s, ease in-out
            q = M.seg(t, it["sweep"], it["sweep"] + .55)
            if 0 < q < 1:
                w = M.width_of(it)
                for ds in sub:
                    for d in ds:
                        d.glint = it["x"] - w / 2 - 160 + (w + 320) * M.cubic_in_out(q)
        for ds in sub:
            for d in ds:
                d.cx += dx * .5; d.y += dy * .5           # text shakes half as much: reads as depth
        M.paint(back if it["fx"] == "behind" else front, sub, th)
        sparks += M.ember_particles(it, t, th)

    out = bg
    if back.a.any():
        a = back.a if matte is None else back.a * (1 - matte)
        pre = back.p if matte is None else back.p * (1 - matte[..., None])
        out = pre + out * (1 - a[..., None])

    # ---- local shade: a soft dark cloud only where type sits. Replaces outline + hard shadow.
    if front.a.any():
        small = Image.fromarray((np.clip(front.a, 0, 1) * 255).astype(np.uint8)).resize((135, 240), Image.BOX)
        sh = small.filter(ImageFilter.GaussianBlur(7)).resize((M.W, M.H), Image.BICUBIC)
        sh = np.clip(np.asarray(sh, np.float32) / 255 * 2.3, 0, 1)
        out = out * (1 - R.get("shade", .80) * sh)[..., None]
        out = front.p + out * (1 - np.clip(front.a, 0, 1))[..., None]

    for x, y, r, k in sparks:
        x0, x1, y0, y1 = max(0, int(x - 12)), min(M.W, int(x + 13)), max(0, int(y - 12)), min(M.H, int(y + 13))
        if x1 > x0 and y1 > y0:
            yy, xx = np.mgrid[y0:y1, x0:x1]
            out[y0:y1, x0:x1] += (np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (r * r)) * k * 1.6)[..., None] * M.rgb(th["accent"])

    # ---- light: bloom from the type and from bright plate areas, two radii, screened on
    src = (front.p * (.30 + .9 * kick) + np.clip(out - .78, 0, 1) * .9)[::4, ::4]
    b = np.zeros((480, 270, 3), np.float32)
    for rad, g in ((4, .34), (16, .42)):
        for c in range(3):
            im = Image.fromarray(np.ascontiguousarray(src[..., c]))
            # Pillow cannot blur F images: three box passes via resize is a good Gaussian stand-in
            q = max(2, rad)
            lo = im.resize((270 // q * 2, 480 // q * 2), Image.BOX).resize((270, 480), Image.BICUBIC)
            b[..., c] += np.asarray(lo) * g
    tint = M.rgb(th["glow"]) * .55 + .45
    b = np.stack([np.asarray(Image.fromarray(b[..., c] * tint[c]).resize((M.W, M.H), Image.BICUBIC)) for c in range(3)], -1)
    b = np.clip(b, 0, 1)
    out = 1 - (1 - np.clip(out, 0, 1)) * (1 - b)
    if kick > .25 or flash > .01:
        out = out + (flash + .16 * kick) * VIGN[..., None] * M.rgb(th["light"])

    # ---- finish: vignette, then grain last so it sits on everything
    out = out * (.45 + .55 * VIGN[..., None])
    g = GRAIN[(i * 137) % 300:(i * 137) % 300 + M.H, (i * 211) % 300:(i * 211) % 300 + M.W]
    out = out + g[..., None] * (.028 + .012 * (1 - out.mean(-1, keepdims=True)))
    if R.get("labels"):
        out = label(out, s)
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)


def label(out, s):
    im = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    f = M.font("support", 40)
    d.text((120, 1330), s.get("label", ""), font=f, fill="#FFFFFF", anchor="ls")
    d.text((120, 1384), s.get("note", ""), font=M.font("support", 30), fill="#B9C2D6", anchor="ls")
    return np.asarray(im, np.float32) / 255


def init(reel):
    global R, VIGN, GRAIN
    R = reel
    yy, xx = np.mgrid[0:M.H, 0:M.W].astype(np.float32)
    VIGN = np.exp(-(((xx - M.W / 2) / 900) ** 2 + ((yy - M.H * .46) / 1350) ** 2) ** 1.3)
    GRAIN = np.random.default_rng(1).standard_normal((M.H + 300, M.W + 300)).astype(np.float32)


def job(i):
    return frame(i).tobytes()


def cues(r):
    """Sound follows picture: one cue per landing, chosen by effect. Override with "cue" (or null for silence)."""
    auto = dict(slam="hit", roll="thump", rise="tick", track="shimmer", focus="whoosh", behind=None, cut=None)
    out = []
    for it in r["text"]:
        c = it["cue"] if "cue" in it else auto[it["fx"]]
        if c:
            out += [(a, c) for a in M.landings(it)]
        if it.get("sweep") is not None:
            out.append((it["sweep"] + .27, "shimmer"))
    for s in r["shots"][1:]:
        c = s.get("cue", {"whip": "whoosh", "flash": "hit", "drop": "hit"}.get(s.get("transition")))
        if c:
            out.append((s["start"], c))
    return out + [tuple(c) for c in r.get("cues", [])]


def run(*a):
    return subprocess.run([FFMPEG, "-hide_banner", "-y", *map(str, a)], capture_output=True, text=True)


def where(r, key, p):
    return Path(r.get("_" + key + "_dir", r["dir"])) / p


def sound_files(r):
    """Cue name to sound file. null means silence (a sound the brand does not use)."""
    return {k: None if v is None else clip_sound(where(r, "sound_files", v)) for k, v in r.get("sound_files", {}).items()}


def bed_sound(r):
    return clip_sound(where(r, "bed_file", r["bed_file"])) if r.get("bed_file") else None


def own_sound(r):
    """The end card's sound, and the sound of any shot marked "keep_sound" (a person talking)."""
    out = []
    for s in r["shots"]:
        if "video" in s and s.get("end_card"):
            out.append((s["start"], clip_sound(Path(r["dir"]) / s["video"]), "card"))
        elif "video" in s and s.get("keep_sound"):
            out.append((s["start"], clip_sound(Path(r["dir"]) / s["video"], s.get("offset", 0), s["end"] - s["start"]), "voice"))
    return out


def clip_sound(path, start=0, dur=None):
    """A clip's own sound as stereo floats. Empty if the clip is silent."""
    p = subprocess.run([FFMPEG, "-v", "error", "-ss", str(start), "-i", str(path), *(["-t", str(dur)] if dur else []), "-vn", "-ac", "2", "-ar", str(S.SR), "-f", "s16le", "-"], capture_output=True)
    return np.frombuffer(p.stdout, "<i2").reshape(-1, 2) / 32768


def audio(r, tmp):
    """Mix, then set loudness: -14 LUFS, true peak under -1 dBTP, 48 kHz stereo."""
    raw, out = Path(tmp) / "raw.wav", Path(tmp) / "mix.wav"
    if r.get("music"):
        src = Path(r["dir"]) / r["music"]
    else:
        x = S.mix(cues(r), r["duration"], [(s["start"], s["end"], s.get("plate")) for s in r["shots"]], r["beat"],
                  own=own_sound(r), files=sound_files(r), bed_file=bed_sound(r))
        with wave.open(str(raw), "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(S.SR)
            w.writeframes((np.clip(x, -1, 1) * 32000).astype("<i2").tobytes())
        src = raw
    gain = 0.0
    for _ in range(3):      # measure, correct, repeat: lands within 0.3 LU
        f = f"volume={gain:.2f}dB,alimiter=limit=0.80:level=false:attack=2:release=60,aresample={S.SR}"
        run("-i", src, "-af", f, "-ac", 2, "-ar", S.SR, "-t", r["duration"], out)
        log = run("-i", out, "-af", "ebur128", "-f", "null", "-").stderr
        gain += -14 - float(log.rsplit("I:", 1)[1].split("LUFS")[0])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reel"); ap.add_argument("-o", "--out", default="out/reel.mp4")
    ap.add_argument("--theme", choices=list(M.THEMES)); ap.add_argument("--still", type=float)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    a = ap.parse_args()
    r = load(a.reel, a.theme)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for k, s in enumerate(r["shots"]):
            if "video" in s:
                d = Path(tmp) / f"shot{k}"; d.mkdir()
                v = run("-i", Path(r["dir"]) / s["video"], "-vf",
                        f"fps={r['fps']},scale={M.W}:{M.H}:force_original_aspect_ratio=increase,crop={M.W}:{M.H}", "-q:v", 2, d / "%05d.jpg")
                s["_frames"], s["_count"] = str(d), len(list(d.glob("*.jpg")))
                if not s["_count"]:
                    sys.exit(f"could not read {s['video']}:\n{v.stderr[-600:]}")
        if a.still is not None:
            init(r)
            Image.fromarray(frame(round(a.still * r["fps"]))).save(a.out)
            return
        wav, n = audio(r, tmp), round(r["duration"] * r["fps"])
        ff = subprocess.Popen([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{M.W}x{M.H}", "-r", str(r["fps"]), "-i", "-", "-i", str(wav), "-map", "0:v", "-map", "1:a",
                               "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow",
                               "-crf", str(r.get("crf", 18)), "-maxrate", "16M", "-bufsize", "32M",   # grain is costly: cap it
                               "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                               "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                               "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
        with get_context("spawn").Pool(a.workers, init, (r,)) as pool:
            for i, b in enumerate(pool.imap(job, range(n))):
                ff.stdin.write(b)
                if i % 24 == 0:
                    print(f"\r{i}/{n}", end="", flush=True)
        ff.stdin.close()
        if ff.wait():
            sys.exit("ffmpeg failed")
    print(f"\rwrote {a.out} ({n} frames, {r['duration']} s)")


if __name__ == "__main__":
    main()
