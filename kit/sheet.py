#!/usr/bin/env python3
"""Contact sheet, so you can SEE motion as stills.  python3 kit/sheet.py in.mp4 START SECONDS COLS ROWS out.png"""
import os, shutil, subprocess, sys
src, start, secs, cols, rows, out = sys.argv[1:7]
n = int(cols) * int(rows)
ff = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
subprocess.run([ff, "-v", "error", "-y", "-ss", start, "-i", src, "-vf",
                f"fps={n / float(secs)},scale=216:-1,tile={cols}x{rows}:padding=4", "-frames:v", "1", out], check=True)
