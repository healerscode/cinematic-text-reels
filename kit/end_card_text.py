"""Change ONLY the button text on the approved end card. Use it only for button text the owner has approved.

  python3 kit/end_card_text.py "LEARN MORE" brand/end-card-general.mp4
"""
import os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
import shutil, sys
F = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "brand/end-card.mp4"); TEXT, OUT = sys.argv[1], sys.argv[2]
raw = subprocess.run([F, "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, 1920, 1080, 3).copy()
def pill(f):
    reg = f[1500:1700].astype(int)
    m = (reg[..., 0] > 180) & (reg[..., 1] > 100) & (reg[..., 1] < 190) & (reg[..., 2] < 90)
    if m.sum() < 50: return None
    ys, xs = np.nonzero(m); return xs.min(), xs.max(), ys.min() + 1500, ys.max() + 1500, np.median(reg[m], 0)
rest = pill(v[-1]); x0, x1, y0, y1, _ = rest; W0, H0 = x1 - x0, y1 - y0
inner = v[-1][y0 + 12:y1 - 12, x0 + 50:x1 - 50].astype(int)
dark = inner.sum(-1) < 200; rows = np.nonzero(dark.any(1))[0]; cap = rows.max() - rows.min() + 1
ink = tuple(int(c) for c in np.median(inner[dark], 0)); print("cap", cap, "ink", ink, "rest", rest[:4])
font_path = os.path.join(ROOT, "fonts/Anton-Regular.woff2")
def anton(size): return ImageFont.truetype(font_path, size)
size = 40
while True:  # find the font size whose capital height matches the original
    b = anton(size).getbbox("E"); 
    if b[3] - b[1] >= cap: break
    size += 1
for i, f in enumerate(v):
    p = pill(f)
    if p is None: continue
    a0, a1, b0, b1, col = p; s = (a1 - a0) / W0
    cx, cy = (a0 + a1) / 2, (b0 + b1) / 2
    ix, iy = int(H0 * .36 * s), int(10 * s)
    im = Image.fromarray(f); d = ImageDraw.Draw(im)
    d.rectangle([a0 + ix, b0 + iy, a1 - ix, b1 - iy], fill=tuple(int(c) for c in col))
    k = 2; fs = int(round(size * s * k)); ft = anton(fs)
    t = Image.new("L", ((a1 - a0) * k, (b1 - b0) * k), 0); dt = ImageDraw.Draw(t)
    dt.text((t.width / 2, t.height / 2), TEXT, font=ft, fill=255, anchor="mm")
    t = t.resize((a1 - a0, b1 - b0), Image.LANCZOS)
    im.paste(Image.new("RGB", t.size, ink), (a0, b0), t)
    v[i] = np.asarray(im)
p = subprocess.Popen([F, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "24", "-i", "-", "-i", SRC,
                      "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "copy",
                      "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
p.stdin.write(v.tobytes()); p.stdin.close(); p.wait()
subprocess.run([F, "-v", "error", "-y", "-sseof", "-0.2", "-i", OUT, "-frames:v", "1", "-q:v", "3", OUT.rsplit(".", 1)[0] + ".jpg"])
