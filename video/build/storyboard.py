"""Write video/storyboard.md from the timeline (timings always match the render)."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
tl = json.loads((ROOT / "video/work/timeline.json").read_text(encoding="utf-8"))
NOTES = {
 "code_hook": "Real BlockLottery source (lines 3-25) types in. Engagement: pause-and-predict card with a 5 s countdown, then line 15 turns red and the live result chip appears.",
 "title": "Title card: project, course, group, three member chips.",
 "bullets": "Four problem cards appear one per sentence (icon + text).",
 "outputs": "Goal card, then four output cards (7 families, 1 risk level, lines, 3 similar contracts).",
 "recap": "Engagement: one-sentence recap card closing the act.",
 "datasets": "Dataset A and Dataset B cards appear with their sentences.",
 "funnel": "Engagement: animated data pipeline; each funnel bar grows as it is narrated, then the train / validation / test split boxes.",
 "compare": "Two big numbers: random split 58.5% vs clone-cluster split 0.0%.",
 "pipeline": "Engagement: five-stage method pipeline; each stage lights up as it is narrated; MLP architecture strip.",
 "v2": "Honest correction card: overlap found, model-v2 fix, v1 vs v2 validation PR-AUC bars.",
 "model_bars": "Six test PR-AUC bars with 95% interval whiskers; dashed amber ghosts show random-split inflation.",
 "smartbugs": "Three SmartBugs stat cards, then recall per confirmed family.",
 "hitrate": "Top-1 / top-3 line hit rate vs random-line baseline (bar pairs).",
 "split": "Engagement: split screen, expected human annotation (left) vs model output (right); success (etherstore) then failure (old_blockhash).",
 "latency": "Three latency stat cards.",
 "clip": "Live app recording (Playwright, 1920x1080) with per-sentence zoom; 'Not an audit' badge pinned in the top bar for the whole act.",
 "tryit": "Engagement: 'try it yourself' terminal card with the exact reproduce steps.",
 "team": "Three member cards, credited per README.",
 "limits": "Limitations (left) and next steps (right).",
 "end": "Closing card: repository link, full disclaimer, music credit.",
}
mm = lambda x: f"{int(x//60)}:{int(x%60):02d}"
L = ["# Storyboard: Muhafiz.sol implementation video", "",
     f"Length {mm(tl['duration'])} at 1920x1080, 30 fps. Seven acts, each a chapter (see `chapters.txt`).",
     "Persistent chrome: chapter markers top-left (current act highlighted), `Source:` file label under the top bar",
     "(replaced by the 'Not an audit' badge during the live demo), burned-in captions at the bottom.",
     "Transitions: 0.3 s dip through the background between scenes; no wipes.", "",
     "Planned vs actual act timings: the brief's plan was Hook 0:30, Problem 0:45, Data 1:00, Method 1:15, Results 1:30,",
     "Demo 1:30, Close 1:00. The narration set the real lengths below; Results runs longer because it includes the",
     "split-screen success/failure case.", ""]
for a in tl["acts"]:
    L += [f"## Act {a['act']}: {a['name']} ({mm(a['start'])}-{mm(a['end'])})", ""]
    for s in [x for x in tl["scenes"] if x["act"] == a["act"]]:
        L.append(f"- **{mm(s['start'])}-{mm(s['end'])}** `{s['kind']}`: {NOTES.get(s['kind'], '')}")
    L.append("")
(ROOT / "video/storyboard.md").write_text("\n".join(L), encoding="utf-8")
print("ok")
