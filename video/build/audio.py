"""Assemble the narration track (no music) and normalise to -16 LUFS integrated.

usage: python audio.py <ffmpeg_exe>
writes video/work/narration.wav, video/work/mix.wav, video/audio/voiceover.m4a
"""

import array
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

FF = sys.argv[1]
ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "video" / "work"
TL = json.loads((WORK / "timeline.json").read_text(encoding="utf-8"))
RATE = 48000

# 1) narration: each sentence WAV placed at its timeline start
total = int(TL["duration"] * RATE) + RATE
buf = array.array("h", bytes(2 * total))
for sc in TL["scenes"]:
    for ln in sc["lines"]:
        with wave.open(str(WORK / "tts" / f"{ln['key']}.wav"), "rb") as w:
            assert w.getframerate() == RATE and w.getsampwidth() == 2
            a = array.array("h", w.readframes(w.getnframes()))
        off = int(ln["start"] * RATE)
        buf[off: off + len(a)] = a
nar = WORK / "narration.wav"
with wave.open(str(nar), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(buf.tobytes())
(ROOT / "video" / "audio").mkdir(parents=True, exist_ok=True)

# 2) narration only (no music): light high-pass and gentle compression, stereo
raw = WORK / "mix_raw.wav"
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(nar),
                "-af", "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120",
                "-ac", "2", "-ar", str(RATE), str(raw)], check=True)

# 3) two-pass loudnorm to -16 LUFS, true peak -1.5 dBTP
p = subprocess.run([FF, "-hide_banner", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                    "-f", "null", "-"], capture_output=True, text=True)
m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr, re.S).group(0))
af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
      f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
out = WORK / "mix.wav"
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af", af, "-ar", str(RATE), str(out)], check=True)
# compressed copy of the final soundtrack (voice only) for re-use
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(out), "-c:a", "aac", "-b:a", "96k",
                str(ROOT / "video" / "audio" / "voiceover.m4a")], check=True)

# 4) verify
v = subprocess.run([FF, "-hide_banner", "-i", str(out), "-af", "ebur128=peak=true", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
summary = v[v.rfind("Summary:"):]
print(summary.strip())
