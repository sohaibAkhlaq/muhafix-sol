"""Assemble narration + music bed and normalise to -16 LUFS integrated.

usage: python audio.py <ffmpeg_exe> <music_mp3>
writes video/work/narration.wav, video/work/mix.wav, video/audio/voiceover.wav
"""

import array
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

FF, MUSIC = sys.argv[1], sys.argv[2]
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

# 2) music bed: looped, low under the voice, lifted during the pause-and-predict hold
hook = TL["scenes"][0]
p0 = hook["lines"][2]["start"] + hook["lines"][2]["dur"]
p1 = hook["lines"][3]["start"]
dur = TL["duration"]
vol = f"if(between(t,{p0:.2f},{p1:.2f}),0.32,0.085)"
fc = (f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{dur:.3f},asetpts=N/SR/TB,aresample={RATE},"
      f"volume='{vol}':eval=frame,afade=t=in:st=0:d=1.5,afade=t=out:st={dur - 4:.3f}:d=4[m];"
      f"[0:a]aresample={RATE},highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,volume=1.0[v];"
      f"[v][m]amix=inputs=2:duration=first:normalize=0,atrim=0:{dur:.3f}[mix]")
raw = WORK / "mix_raw.wav"
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(nar), "-i", MUSIC,
                "-filter_complex", fc, "-map", "[mix]", "-ac", "2", str(raw)], check=True)

# 3) two-pass loudnorm to -16 LUFS, true peak -1.5 dBTP
p = subprocess.run([FF, "-hide_banner", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                    "-f", "null", "-"], capture_output=True, text=True)
m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr, re.S).group(0))
af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
      f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
out = WORK / "mix.wav"
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af", af, "-ar", str(RATE), str(out)], check=True)
# voice-only stem for re-recording / editing
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(nar), "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(RATE), str(ROOT / "video" / "audio" / "voiceover.wav")], check=True)

# 4) verify
v = subprocess.run([FF, "-hide_banner", "-i", str(out), "-af", "ebur128=peak=true", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
summary = v[v.rfind("Summary:"):]
print(summary.strip())
