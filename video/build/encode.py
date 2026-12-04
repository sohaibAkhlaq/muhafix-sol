"""Encode frames + mix into video/muhafiz_implementation.mp4 (H.264, 1080p30, AAC).

- picks a settled poster frame, saves video/brag.jpg and bakes it in as frame 0
  (replacing frame 0, so duration and audio sync are unchanged)
- embeds chapter markers (one per act) and the SRT as a soft subtitle track;
  captions are also burned into the picture by the compositor

usage: python encode.py <ffmpeg_exe>
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

FF = sys.argv[1]
ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "video" / "work"
TL = json.loads((WORK / "timeline.json").read_text(encoding="utf-8"))
FPS = TL["fps"]
frames = WORK / "render"

# poster: the title card once fully settled (scene 1, 1.8 s in)
title = next(s for s in TL["scenes"] if s["kind"] == "title")
pf = int((title["start"] + 1.8) * FPS) + 1
poster = frames / f"r_{pf:05d}.jpg"
shutil.copy(poster, ROOT / "video" / "brag.jpg")
first = frames / "r_00001.jpg"
if not (WORK / "r_00001_original.jpg").exists():
    shutil.copy(first, WORK / "r_00001_original.jpg")
shutil.copy(poster, first)

meta = [";FFMETADATA1", "title=Muhafiz.sol: implementation video (AI2002, Group 39)", "artist=Group 39",
        "comment=Not an audit. First-pass triage aid."]
for a in TL["acts"]:
    meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(a['start'] * 1000)}",
             f"END={int(a['end'] * 1000)}", f"title={a['act']}. {a['name']}"]
(WORK / "chapters.ffmeta").write_text("\n".join(meta) + "\n", encoding="utf-8")

out = ROOT / "video" / "muhafiz_implementation.mp4"
tmp = WORK / "encode_tmp.mp4"
cmd = [FF, "-hide_banner", "-loglevel", "error", "-stats", "-y",
       "-framerate", str(FPS), "-i", str(frames / "r_%05d.jpg"),
       "-i", str(WORK / "mix.wav"),
       "-i", str(WORK / "chapters.ffmeta"),
       "-i", str(ROOT / "video" / "captions.srt"),
       "-map", "0:v", "-map", "1:a", "-map", "3:s", "-map_metadata", "2", "-map_chapters", "2",
       "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
       "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-r", str(FPS), "-g", str(2 * FPS), "-keyint_min", str(FPS),
       "-profile:v", "high", "-level", "4.1",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
       "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
       "-t", f"{TL['frames'] / FPS:.3f}", "-movflags", "+faststart", str(tmp)]
subprocess.run(cmd, check=True)
tmp.replace(out)  # only a complete encode ever replaces the deliverable
print("wrote", out, f"{out.stat().st_size / 1e6:.1f} MB")
