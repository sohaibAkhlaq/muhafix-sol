"""Audit the finished MP4: speech vs captions alignment, soft-subtitle track vs captions.srt.

usage: python audit.py <ffmpeg_exe>
Decodes the MP4's own audio (not the intermediate WAVs), so it checks what viewers hear.
Writes video/work/audit.json and prints a summary.
"""

import array
import json
import re
import subprocess
import sys
from pathlib import Path

FF = sys.argv[1]
ROOT = Path(__file__).resolve().parents[2]
MP4 = ROOT / "video" / "muhafiz_implementation.mp4"
WORK = ROOT / "video" / "work"
TL = json.loads((WORK / "timeline.json").read_text(encoding="utf-8"))
SR, HOP = 16000, 160  # 10 ms analysis frames

pcm = subprocess.run([FF, "-v", "error", "-i", str(MP4), "-map", "0:a", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                     capture_output=True, check=True).stdout
a = array.array("h", pcm)
rms = []
for i in range(0, len(a) - HOP, HOP):
    seg = a[i:i + HOP]
    rms.append((sum(x * x for x in seg) / HOP) ** 0.5)
thr = 0.04 * sorted(rms)[int(len(rms) * 0.98)]       # 4% of a loud speech level
voiced = [r > thr for r in rms]
T = lambda k: k * HOP / SR


def first_voiced(t0, t1):
    for k in range(max(0, int(t0 * 100)), min(len(voiced), int(t1 * 100))):
        if voiced[k]:
            return T(k)
    return None


def last_voiced(t0, t1):
    for k in range(min(len(voiced), int(t1 * 100)) - 1, max(0, int(t0 * 100)) - 1, -1):
        if voiced[k]:
            return T(k)
    return None


# 1) each sentence: measured speech onset/offset vs planned caption window
rows = []
for sc in TL["scenes"]:
    for ln in sc["lines"]:
        on = first_voiced(ln["start"] - 0.15, ln["start"] + 0.6)  # gap between sentences is 0.32 s
        off = last_voiced(ln["start"] + ln["dur"] - 0.6, ln["start"] + ln["dur"] + 0.3)
        rows.append({"key": ln["key"], "start": ln["start"], "end": round(ln["start"] + ln["dur"], 3),
                     "speech_on": on, "speech_off": off,
                     "on_err_ms": None if on is None else round((on - ln["start"]) * 1000),
                     "off_err_ms": None if off is None else round((off - ln["start"] - ln["dur"]) * 1000)})
on_errs = [abs(r["on_err_ms"]) for r in rows if r["on_err_ms"] is not None]
off_errs = [abs(r["off_err_ms"]) for r in rows if r["off_err_ms"] is not None]
missing = [r["key"] for r in rows if r["speech_on"] is None or r["speech_off"] is None]

# 2) speech outside any caption, caption time with no speech
caps = TL["captions"]
def in_caption(t):
    return any(c["start"] - 0.1 <= t <= c["end"] + 0.1 for c in caps)
speech_frames = [k for k, v in enumerate(voiced) if v]
uncaptioned = [T(k) for k in speech_frames if not in_caption(T(k))]
# merge uncaptioned speech into spans
spans = []
for t in uncaptioned:
    if spans and t - spans[-1][1] <= 0.05:
        spans[-1][1] = t
    else:
        spans.append([t, t])
spans = [s for s in spans if s[1] - s[0] >= 0.15]

# 3) soft subtitle track in the MP4 == captions.srt
srt_mp4 = subprocess.run([FF, "-v", "error", "-i", str(MP4), "-map", "0:s:0", "-f", "srt", "-"],
                         capture_output=True, text=True, encoding="utf-8").stdout
norm = lambda s: re.sub(r"\s+", " ", s).strip()
srt_file = (ROOT / "video" / "captions.srt").read_text(encoding="utf-8")
cues_mp4 = re.findall(r"(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})\n(.+?)(?:\n\n|\Z)", srt_mp4.replace("\r", ""), re.S)
cues_file = re.findall(r"(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})\n(.+?)(?:\n\n|\Z)", srt_file.replace("\r", ""), re.S)
def secs(x):
    h, m, s = x.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)
same_text = [norm(a[2]) == norm(b[2]) for a, b in zip(cues_mp4, cues_file)]
max_dt = max((abs(secs(a[0]) - secs(b[0])) for a, b in zip(cues_mp4, cues_file)), default=None)

report = {
    "sentences": len(rows),
    "onset_error_ms": {"median": sorted(on_errs)[len(on_errs) // 2], "max": max(on_errs)},
    "offset_error_ms": {"median": sorted(off_errs)[len(off_errs) // 2], "max": max(off_errs)},
    "sentences_without_detected_speech": missing,
    "speech_spans_outside_captions": [[round(a, 2), round(b, 2)] for a, b in spans],
    "soft_track_cues": len(cues_mp4), "srt_cues": len(cues_file),
    "soft_track_text_matches_srt": all(same_text) and len(cues_mp4) == len(cues_file),
    "soft_track_max_time_diff_s": max_dt,
    "worst_sentences": sorted(rows, key=lambda r: -max(abs(r["on_err_ms"] or 0), abs(r["off_err_ms"] or 0)))[:5],
}
(WORK / "audit.json").write_text(json.dumps({"summary": report, "rows": rows}, indent=1), encoding="utf-8")
print(json.dumps(report, indent=1))
