"""Render every narration sentence to its own WAV with the Windows speech engine.

Voice: Microsoft Hazel Desktop (en-GB), the best voice installed on the build
machine. One WAV per sentence gives exact caption timing.

usage: python video/build/tts.py   (from the repository root)
writes video/work/tts/s<scene>_<line>.wav and video/work/tts/durations.json
"""

import json
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scenes import normalised  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "video" / "work" / "tts"
OUT.mkdir(parents=True, exist_ok=True)
VOICE = "Microsoft Hazel Desktop"
RATE = 2

jobs = []
for sc in normalised():
    for j, ln in enumerate(sc["lines"]):
        jobs.append({"key": f"s{sc['id']:02d}_{j:02d}", "say": ln["say"], "path": str(OUT / f"s{sc['id']:02d}_{j:02d}.wav")})
(OUT / "jobs.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")

ps = f"""
Add-Type -AssemblyName System.Speech
$jobs = Get-Content -Raw -Encoding UTF8 '{OUT / "jobs.json"}' | ConvertFrom-Json
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('{VOICE}')
$s.Rate = {RATE}
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(48000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
foreach ($j in $jobs) {{
  $s.SetOutputToWaveFile($j.path, $fmt)
  $s.Speak($j.say)
}}
$s.SetOutputToNull()
"""
subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def trimmed_duration(path: str) -> float:
    """Duration of a WAV after trimming leading/trailing near-silence (in place)."""
    with wave.open(path, "rb") as w:
        n, rate, width = w.getnframes(), w.getframerate(), w.getsampwidth()
        raw = w.readframes(n)
    import array
    a = array.array("h", raw)
    thr = 300
    first = next((i for i, v in enumerate(a) if abs(v) > thr), 0)
    last = next((i for i in range(len(a) - 1, -1, -1) if abs(a[i]) > thr), len(a) - 1)
    pad = int(0.04 * rate)
    a = a[max(0, first - pad): min(len(a), last + pad)]
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(a.tobytes())
    return len(a) / rate


durs = {j["key"]: round(trimmed_duration(j["path"]), 3) for j in jobs}
(OUT / "durations.json").write_text(json.dumps(durs, indent=1), encoding="utf-8")
print(f"{len(durs)} sentences, {sum(durs.values()):.1f} s of speech")
