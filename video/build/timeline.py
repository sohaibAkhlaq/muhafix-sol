"""Build the video timeline from scenes.py + measured narration durations.

Outputs
  video/work/timeline.json   everything compose.html needs to draw any frame
  video/captions.srt         captions, word for word with the narration
  video/chapters.txt         YouTube-style chapter list (one per act)
  video/script.md            narration with timings and chapter markers
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scenes import ACTS, normalised  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "video" / "work"
GAP = 0.32          # silence between sentences
PRE = 0.45          # visual lead-in before a scene's first sentence
HOLD = 0.7          # hold after a scene's last sentence
FPS = 30
CAP_WORDS = 15      # max words per caption chunk

durs = json.loads((WORK / "tts" / "durations.json").read_text())
events = {e["event"]: e["t"] for e in json.loads((WORK / "capture" / "events.json").read_text())}


def clip_window(spec):
    if spec is None:
        return None
    if len(spec) == 3:
        a = events[spec[0]] + spec[1]
        return [round(a, 3), round(a + spec[2], 3)]
    return [round(events[spec[0]] + spec[1], 3), round(events[spec[2]] + spec[3], 3)]


def read_code(path):
    return (ROOT / path).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def chunks(text):
    """Split a sentence into near-equal caption chunks (<= CAP_WORDS words), preferring breaks after punctuation."""
    import math
    words = text.split()
    if len(words) <= CAP_WORDS:
        return [text]
    n = math.ceil(len(words) / (CAP_WORDS - 1))
    out, i = [], 0
    for part in range(n, 1, -1):
        target = i + round((len(words) - i) / part)
        best, best_cost = target, 99
        for j in range(max(i + 4, target - 3), min(len(words) - 3, target + 4)):
            cost = abs(j - target) - (2.5 if re.search(r"[,:;.?]$", words[j - 1]) else 0)
            if cost < best_cost:
                best, best_cost = j, cost
        out.append(" ".join(words[i:best]))
        i = best
    out.append(" ".join(words[i:]))
    return out


t = 0.0
scenes, captions = [], []
for sc in normalised():
    pre = sc.get("pre", PRE)
    hold = sc.get("hold", HOLD)
    pauses = {int(k): v for k, v in sc.get("pause_after", {}).items()}
    start = t
    cur = start + pre
    lines = []
    for j, ln in enumerate(sc["lines"]):
        key = f"s{sc['id']:02d}_{j:02d}"
        d = durs[key]
        extra = pauses.get(j, 0.0)
        lines.append({"key": key, "text": ln["text"], "start": round(cur, 3), "dur": d,
                      "slot": round(d + GAP + extra, 3), "pause": extra, "clip": clip_window(ln["clip"])})
        # caption chunks timed by character share of the spoken duration
        parts = chunks(ln["text"])
        total = sum(len(p) for p in parts)
        ct = cur
        for p in parts:
            cd = d * len(p) / total
            captions.append({"start": round(ct, 3), "end": round(ct + cd, 3), "text": p})
            ct += cd
        cur += d + GAP + extra
    end = cur - GAP + hold
    data = dict(sc.get("data", {}))
    if sc["kind"] == "code_hook":
        data["code"] = read_code(data["file"])
    if sc["kind"] == "split":
        for case in data["cases"]:
            code = read_code(case["file"])
            a, b = case["window"]
            case["lines"] = [[n, code[n - 1]] for n in range(a, b + 1)]
    scenes.append({"id": sc["id"], "act": sc["act"], "act_name": ACTS[sc["act"]], "kind": sc["kind"],
                   "start": round(start, 3), "end": round(end, 3), "lines": lines, "data": data})
    t = end

total = round(t, 3)
acts = []
for a, name in ACTS.items():
    s = [x for x in scenes if x["act"] == a]
    acts.append({"act": a, "name": name, "start": s[0]["start"], "end": s[-1]["end"]})

timeline = {"fps": FPS, "duration": total, "frames": int(round(total * FPS)), "acts": acts,
            "scenes": scenes, "captions": captions, "capture_fps": 25}
(WORK / "timeline.json").write_text(json.dumps(timeline, indent=1, ensure_ascii=False), encoding="utf-8")


def ts(x, sep=","):
    h, rem = divmod(x, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}{sep}{int(round((s % 1) * 1000)) % 1000:03d}"


srt = []
for i, c in enumerate(captions, 1):
    srt.append(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n")
(ROOT / "video" / "captions.srt").write_text("\n".join(srt), encoding="utf-8")


def mmss(x):
    return f"{int(x // 60)}:{int(x % 60):02d}"


(ROOT / "video" / "chapters.txt").write_text(
    "\n".join(f"{mmss(a['start'])} {a['act']}. {a['name']}" for a in acts) + "\n", encoding="utf-8")

md = ["# Muhafiz.sol implementation video: narration script", "",
      f"Total length {mmss(total)} ({total:.1f} s). Voice: Microsoft Hazel (en-GB) via Windows speech, rate +2. "
      "Captions in `captions.srt` are generated from these exact sentences.", ""]
for a in acts:
    md += [f"## {mmss(a['start'])} · Act {a['act']}: {a['name']}", ""]
    for s in [x for x in scenes if x["act"] == a["act"]]:
        md.append(f"*Visual: `{s['kind']}` ({mmss(s['start'])}-{mmss(s['end'])})*")
        md.append("")
        for ln in s["lines"]:
            md.append(f"- **{mmss(ln['start'])}** {ln['text']}" + (f"  *(hold {ln['pause']:.0f} s)*" if ln["pause"] else ""))
        md.append("")
(ROOT / "video" / "script.md").write_text("\n".join(md), encoding="utf-8")
print(f"duration {mmss(total)} ({total:.1f}s), {timeline['frames']} frames, {len(captions)} captions")
for a in acts:
    print(f"  {mmss(a['start'])}-{mmss(a['end'])}  Act {a['act']} {a['name']}")
