# Storyboard: Muhafiz.sol implementation video

Length 7:52 at 1920x1080, 30 fps. Seven acts, each a chapter (see `chapters.txt`).
Persistent chrome: chapter markers top-left (current act highlighted), `Source:` file label under the top bar
(replaced by the 'Not an audit' badge during the live demo), burned-in captions at the bottom.
Transitions: 0.3 s dip through the background between scenes; no wipes.

Planned vs actual act timings: the brief's plan was Hook 0:30, Problem 0:45, Data 1:00, Method 1:15, Results 1:30,
Demo 1:30, Close 1:00. The narration set the real lengths below; Results runs longer because it includes the
split-screen success/failure case.

## Act 1: Hook (0:00-0:42)

- **0:00-0:35** `code_hook`: Real BlockLottery source (lines 3-25) types in. Engagement: pause-and-predict card with a 5 s countdown, then line 15 turns red and the live result chip appears.
- **0:35-0:42** `title`: Title card: project, course, group, three member chips.

## Act 2: The problem (0:42-1:27)

- **0:42-1:00** `bullets`: Four problem cards appear one per sentence (icon + text).
- **1:00-1:24** `outputs`: Goal card, then four output cards (7 families, 1 risk level, lines, 3 similar contracts).
- **1:24-1:27** `recap`: Engagement: one-sentence recap card closing the act.

## Act 3: Data (1:27-2:27)

- **1:27-1:48** `datasets`: Dataset A and Dataset B cards appear with their sentences.
- **1:48-2:12** `funnel`: Engagement: animated data pipeline; each funnel bar grows as it is narrated, then the train / validation / test split boxes.
- **2:12-2:24** `compare`: Two big numbers: random split 58.5% vs clone-cluster split 0.0%.
- **2:24-2:27** `recap`: Engagement: one-sentence recap card closing the act.

## Act 4: Method (2:27-3:40)

- **2:27-3:09** `pipeline`: Engagement: five-stage method pipeline; each stage lights up as it is narrated; MLP architecture strip.
- **3:09-3:36** `v2`: Honest correction card: overlap found, model-v2 fix, v1 vs v2 validation PR-AUC bars.
- **3:36-3:40** `recap`: Engagement: one-sentence recap card closing the act.

## Act 5: Results (3:40-5:43)

- **3:40-4:04** `model_bars`: Six test PR-AUC bars with 95% interval whiskers; dashed amber ghosts show random-split inflation.
- **4:04-4:35** `smartbugs`: Three SmartBugs stat cards, then recall per confirmed family.
- **4:35-4:54** `hitrate`: Top-1 / top-3 line hit rate vs random-line baseline (bar pairs).
- **4:54-5:28** `split`: Engagement: split screen, expected human annotation (left) vs model output (right); success (etherstore) then failure (old_blockhash).
- **5:28-5:39** `latency`: Three latency stat cards.
- **5:39-5:43** `recap`: Engagement: one-sentence recap card closing the act.

## Act 6: Live demo (5:43-7:07)

- **5:43-6:53** `clip`: Live app recording (Playwright, 1920x1080) with per-sentence zoom; 'Not an audit' badge pinned in the top bar for the whole act.
- **6:53-7:04** `tryit`: Engagement: 'try it yourself' terminal card with the exact reproduce steps.
- **7:04-7:07** `recap`: Engagement: one-sentence recap card closing the act.

## Act 7: Close (7:07-7:52)

- **7:07-7:20** `team`: Three member cards, credited per README.
- **7:20-7:43** `limits`: Limitations (left) and next steps (right).
- **7:43-7:52** `end`: Closing card: repository link, full disclaimer, music credit.
