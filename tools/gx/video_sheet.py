#!/usr/bin/env python3
"""Contact sheet of a test video, to check it without watching it.
usage: video_sheet.py video.mp4 out.png [start_s] [end_s] [step_s]   (needs ffmpeg)"""
import glob
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

video, out = sys.argv[1], sys.argv[2]
start, end, step = (float(x) for x in (sys.argv[3:6] + ["0", "9999", "2"][len(sys.argv[3:6]):]))
with tempfile.TemporaryDirectory() as d:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(start), "-to", str(end), "-i", video,
                    "-vf", f"fps=1/{step},scale=160:160", f"{d}/f%03d.png"], check=True)
    frames = sorted(glob.glob(f"{d}/f*.png"))
    cols = 8
    sheet = Image.new("RGB", (160 * cols, 160 * ((len(frames) + cols - 1) // cols)))
    for i, f in enumerate(frames):
        sheet.paste(Image.open(f), (160 * (i % cols), 160 * (i // cols)))
        ImageDraw.Draw(sheet).text((160 * (i % cols) + 2, 160 * (i // cols) + 2),
                                   f"{start + i * step:.1f}s", fill=(255, 0, 0))
    sheet.save(out)
print(len(frames), "frames")
