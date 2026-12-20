#!/usr/bin/env python3
"""Self-check. Run it before every export and fix every FAIL.

  python3 kit/check.py reels/my-reel.json                 (the plan)
  python3 kit/check.py reels/my-reel.json out/my-reel.mp4 (the plan and the finished file)
"""
import re
import subprocess
import sys

import render as X          # same folder
import motion as M
import numpy as np

bad = 0
CARD = 5.0      # seconds the end card needs so the button and address can be read
LEAD = dict(slam=.21, track=.75, focus=.5, roll=.19, cut=0, behind=.6)


def say(ok, what, detail=""):
    global bad
    bad += not ok
    print(("PASS  " if ok else "FAIL  ") + what + (f"  [{detail}]" if detail else ""))


def lead(it):
    return .29 + .07 * it["text"].count(" ") if it["fx"] == "rise" else LEAD[it["fx"]]


def box(it, text=None, size=None):
    w, c = M.width_of(it, text, size), M.cap_height(it["role"], size or it["size"])
    return it["x"] - w / 2, it["y"] - c, it["x"] + w / 2, it["y"]


def name(it):
    return "/".join(w for w, _ in it["items"]) if it["fx"] == "roll" else it["text"]


r = X.load(sys.argv[1])
words = [it for it in r["text"] if it["role"] != "numeral"]
S = X.SAFE
card = r["shots"][-1] if r["shots"][-1].get("end_card") else None
body = card["start"] if card else r["duration"]      # the text rules apply up to here

if not r.get("labels"):                              # the labelled effects demo has no end card
    say(card, "the last shot is the approved end card", "" if card else 'add {"video": "../brand/end-card.mp4", "end_card": true}')
if card:
    say(card["end"] - card["start"] >= CARD, f"end card on screen at least {CARD} s", f"{card['end'] - card['start']:.2f} s")
    e = [name(i) for i in r["text"] if i["out"] > body]
    say(not e, "nothing drawn over the end card", ", ".join(e))

e = [name(i) for i in words for b in ([box(i, w, z) for (w, _), z in zip(i["items"], i["sizes"])] if i["fx"] == "roll" else [box(i)])
     if b[0] < S["x0"] - 1 or b[2] > S["x1"] + 1 or b[1] < S["y0"] or b[3] > S["y1"]]
say(not e, "all text inside the safe box x 120-960, y 288-1248", ", ".join(e))

e = [f"{name(i)} {M.cap_height(i['role'], i['size'])} px" for i in words if M.cap_height(i["role"], i["size"]) < 38]
say(not e, "no capital letter under 38 px tall", ", ".join(e))

g = r["beat"] / 2
e = [f"{name(i)} @ {a}" for i in words for a in M.landings(i) if abs(a / g - round(a / g)) * g > .5 / r["fps"]]
if r.get("timing") == "voice":
    print("SKIP  half-beat grid: this video is timed to the voice. Land each key word within 2 frames of its spoken stress.")
else:
    say(not e, f"every landing on the half-beat grid ({g:.3f} s)", ", ".join(e))

first = [i for i in r["text"] if min(M.landings(i)) <= 0]
say(bool([i for i in first if i["role"] != "numeral"]), "readable text on frame 0")

e = []
for i in words:
    ends = [b for _, b in i["items"][1:]] + [i["out"]] if i["fx"] == "roll" else [i["out"]]
    for (w, a), o in zip(i["items"] if i["fx"] == "roll" else [(i["text"], i["at"])], ends):
        n = len(w.split())
        if i["exit"] == "embers":
            o -= .8 * .5
        need = min(.45 + .15 * n, 1.2)
        if o - a < need - 1e-6:
            e.append(f"{w}: {o - a:.2f} s, needs {need:.2f}")
say(not e, "every line holds 0.45 s plus 0.15 s per word", "; ".join(e))

e = []
for x, a in enumerate(words):
    for b in words[x + 1:]:
        if min(M.landings(a)) - lead(a) < b["out"] - .12 and min(M.landings(b)) - lead(b) < a["out"] - .12:
            p, q = box(a), box(b)
            if p[0] < q[2] and q[0] < p[2] and p[1] - 18 < q[3] and q[1] - 18 < p[3]:
                e.append(f"{name(a)} / {name(b)}")
say(not e, "no two lines touch, entrances and exits included (18 px gap)", "; ".join(e))

e = []
for k in range(int(r["duration"] * 4)):
    t = k / 4
    on = [i for i in words if min(M.landings(i)) <= t < i["out"]]
    n = sum(len(i["text"].split()) for i in on)
    if n > 9 or len(on) > 4:
        e.append(f"{t} s: {n} words, {len(on)} lines")
say(not e, "never more than 9 words or 4 lines on screen", "; ".join(e))

e = []
last = 0.0
for a in sorted([a for i in words for a in M.landings(i)] + [s["start"] for s in r["shots"]] + [body]):
    if a - last > 2.01:
        e.append(f"{last}-{a} s")
    last = a
say(not e, "something new at least every 2.0 s", ", ".join(e))

e = [name(i) for i in r["text"] if re.search("[\u2013\u2014]", name(i))]
say(not e, "no long dashes in copy", ", ".join(e))

if len(sys.argv) > 2:
    f = sys.argv[2]
    log = X.run("-i", f, "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-").stderr
    v = re.search(r"Video: (\w+).*?(\d{3,4})x(\d{3,4}).*?([\d.]+) fps", log)
    a = re.search(r"Audio: (\w+).*?(\d+) Hz, (\w+)", log)
    say(v and v[1] == "h264" and (v[2], v[3]) == ("1080", "1920"), "H.264, 1080x1920", v and f"{v[1]} {v[2]}x{v[3]} {v[4]} fps")
    say(a and a[2] == "48000" and a[3] == "stereo", "48 kHz stereo audio", a and f"{a[1]} {a[2]} {a[3]}")
    I = float(log.rsplit("I:", 1)[1].split("LUFS")[0]); pk = float(log.rsplit("Peak:", 1)[1].split("dBFS")[0])
    say(abs(I + 14) <= 1, "loudness -14 LUFS, plus or minus 1", f"{I} LUFS")
    say(pk <= -1, "true peak at or under -1 dBTP", f"{pk} dBTP")
    pcm = np.frombuffer(subprocess.run([X.FFMPEG, "-v", "error", "-i", f, "-ac", "1", "-ar", "24000", "-f", "s16le", "-"],
                                       capture_output=True).stdout, "<i2") / 32768
    say(abs(len(pcm) / 24000 - r["duration"]) < .08, "sound runs to the last frame", f"{len(pcm) / 24000:.2f} of {r['duration']} s")
    if not r.get("music"):
        off = []
        for t, c in X.cues(r):
            if c == "hit" and t > .3:
                # attack = where the next 20 ms is loudest compared with the 20 ms before it
                c = np.cumsum(np.r_[0, pcm ** 2]); i, w = int(t * 24000), 480
                j = np.arange(max(w, i - 3600), min(i + 3600, len(pcm) - w), 48)
                off.append((int(j[np.argmax((c[j + w] - c[j] + 1e-3) / (c[j] - c[j - w] + 1e-3))]) - i) / 24000)
        # a brand's own hit may swell into its landing over about 0.1 s, so it gets two frames; a made-up hit gets one
        soft = (r.get("sound_files") or {}).get("hit") is not None
        tol = (2 if soft else 1) / r["fps"]
        say(all(abs(o) <= tol for o in off), f"every hit sounds within {'two frames' if soft else 'one frame'} of its landing",
            "ms: " + " ".join(f"{o * 1000:+.0f}" for o in off))
    if card:
        def grab(*a):
            raw = subprocess.run([X.FFMPEG, "-v", "error", *a, "-frames:v", "1", "-vf", "scale=270:480", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            return np.frombuffer(raw, np.uint8).astype(float)
        src = str(X.Path(r["dir"]) / card["video"])
        p, q = grab("-sseof", "-0.2", "-i", f), grab("-sseof", "-0.2", "-i", src)
        d = np.abs(p - q).mean() if len(p) == len(q) and len(p) else 255
        say(d < 4, "end card matches the approved artwork", f"average difference {d:.1f} of 255")
    low = []
    for i in words:
        for k, at in enumerate(M.landings(i)):
            t = min(at + .25, i["out"] - .1)
            raw = subprocess.run([X.FFMPEG, "-v", "error", "-ss", f"{t:.3f}", "-i", f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            px = (np.frombuffer(raw, np.uint8).reshape(M.H, M.W, 3) / 255.0) ** 2.2 @ np.array([.2126, .7152, .0722])
            d = M.Draw(i["items"][k][0] if i["fx"] == "roll" else i["text"], i["role"], i["sizes"][k] if i["fx"] == "roll" else i["size"], i["track"], i["x"], i["y"], 1 + .012 * (t - at))
            x0, y0, x1, y1, al = M._warp(d)
            if not (al > .9).any():
                continue
            near = np.asarray(M.Image.fromarray((al * 255).astype(np.uint8)).filter(M.ImageFilter.MaxFilter(21))) > 40
            reg = px[y0:y1, x0:x1]
            c = (np.median(reg[al > .9]) + .05) / (np.percentile(reg[near & (al < .02)], 80) + .05)
            low.append((c, d.text))
    e = [f"{w} {c:.1f}:1" for c, w in low if c < 4.5]
    say(not e, "text contrast at least 4.5:1 against what is really behind it", ", ".join(e) or f"lowest {min(low)[0]:.1f}:1 ({min(low)[1]})")

print("\nREADY" if not bad else f"\n{bad} to fix")
sys.exit(bool(bad))
