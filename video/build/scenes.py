"""Single source of truth for the Muhafiz.sol implementation video.

Every scene lists the narration sentences (spoken and captioned word for word)
and the visual it drives. ``say`` overrides only how a sentence is pronounced
by the speech engine (for example "Muhafiz.sol" -> "Muhafiz dot sol"); the
caption always shows ``text``. Each number in a sentence is listed in
video/sources.md with the file it was read from.

Scene keys
  act       act number 1..7 (chapter)
  kind      visual template in compose.html
  lines     list of sentences, or (text, say) pairs
  hold      extra seconds after the last sentence (default 0.6)
  pre       seconds of visual before the first sentence (default 0.4)
  pause_after  {sentence_index: seconds} silent holds after a sentence
  data      template data
"""

ACTS = {
    1: "Hook",
    2: "The problem",
    3: "Data",
    4: "Method",
    5: "Results",
    6: "Live demo",
    7: "Close",
}

LOTTERY_FILE = "app/sample_contracts/04_weak_randomness_lottery.sol"

SCENES = [
    # ------------------------------------------------------------------ Act 1
    dict(act=1, kind="code_hook", pre=0.8, pause_after={2: 5.0}, data=dict(
        file=LOTTERY_FILE, name="BlockLottery.sol", bug_line=15,
        question="Could you spot the bug in a code review?",
        reveal="block.timestamp and block.difficulty are visible to miners, and miners can influence them",
    ), lines=[
        "Here is a short lottery contract written in Solidity.",
        "Players pay for a ticket, and one of them wins the whole balance.",
        "Before we go on: could you spot the bug in a code review? Pause here and look for five seconds.",
        "Here it is. The winner is picked from block timestamp and block difficulty, values that a miner can see and can influence.",
        ("Muhafiz.sol, our AI2002 project, flags this as bad randomness, and the model's prediction on this contract takes about 65 milliseconds.",
         "Muhafiz dot sol, our A I twenty oh two project, flags this as bad randomness, and the model's prediction on this contract takes about 65 milliseconds."),
    ]),
    dict(act=1, kind="title", data=dict(
        title="Muhafiz.sol", sub="Smart contract vulnerability triage",
        meta="AI2002 Artificial Intelligence · Fall 2026 · Group 39",
        members=["Talha Sami", "Sohaib", "Shaiman"],
    ), lines=[
        ("Muhafiz means guardian in Urdu. This is our implementation, from data to a working app.",
         "Muhafiz means guardian in Urdu. This is our implementation, from data to a working app."),
    ]),

    # ------------------------------------------------------------------ Act 2
    dict(act=2, kind="bullets", data=dict(
        heading="Why triage?",
        points=[
            ["Smart contracts hold and move real money", "shield"],
            ["Deployed code is very hard to change", "lock"],
            ["Professional audits are slow and expensive", "clock"],
            ["Many small teams ship without one", "alert"],
        ],
        step_map=[0, 1, 2, 3],
    ), lines=[
        "Smart contracts are programs that hold and move real money on Ethereum.",
        "Once deployed, their code is very hard to change, so a bug that slips through can be exploited by anyone.",
        "Professional audits are the right answer, but they take time and money.",
        "And many students and small teams ship code without one.",
    ]),
    dict(act=2, kind="outputs", data=dict(
        heading="What Muhafiz.sol returns for one contract",
        items=[
            ["7", "weakness family scores", "Each one compared with its own alert threshold"],
            ["1", "overall risk level", "Low, medium, high or critical"],
            ["Lines", "that drive each score", "Found by removing lines one at a time"],
            ["3", "similar known contracts", "Nearest neighbours from the training set"],
        ],
    ), lines=[
        "Our goal is not to replace the auditor. It is triage: point a human at the riskiest code first.",
        "Given Solidity source, the system scores seven weakness families, gives an overall risk level, finds the lines behind each score, and retrieves similar known contracts.",
        "Every prediction comes from models we trained ourselves. No rule-based analyser runs when the app makes a prediction.",
    ]),
    dict(act=2, kind="recap", data=dict(text="Triage, not audit: point a human at the riskiest code first."),
         lines=["In short: triage, not audit."]),

    # ------------------------------------------------------------------ Act 3
    dict(act=3, kind="datasets", data=dict(
        a=dict(name="Dataset A · training", src="Slither Audited Smart Contracts (Rossini, 2022)",
               labels="Labels: Slither detector output (weak, tool-generated)",
               use="Train · validation · in-distribution test"),
        b=dict(name="Dataset B · external test only", src="SmartBugs Curated",
               labels="Labels: human line-level annotations",
               use="Recall per family · line hit rate"),
    ), lines=[
        "We use two datasets with two different jobs.",
        "Dataset A, the Slither Audited Smart Contracts set, trains the model. Its labels come from the Slither analyser, so they are weak, tool-generated labels.",
        "Dataset B, SmartBugs Curated, has human annotations down to the line, and is used only as an external test.",
    ]),
    dict(act=3, kind="funnel", data=dict(
        stages=[
            ["120,608", "raw contracts"],
            ["120,510", "after filtering"],
            ["65,058", "unique after exact de-duplication", "55,452 copies removed (46.0%)"],
            ["31,186", "clone groups (MinHash + LSH, Jaccard ≥ 0.8)"],
        ],
        split=[["Train", "45,540"], ["Validation", "9,759"], ["Test", "9,759"]],
        step_map=[0, 2, 3, 4],
        source="docs/dedup_report.md · reports/tables/dataset_funnel.csv",
    ), lines=[
        "We start from about 120 thousand contracts.",
        "Exact de-duplication removes 46 percent of them as copies, leaving about 65 thousand unique contracts.",
        "Then MinHash with locality-sensitive hashing links near-duplicates into about 31 thousand clone groups.",
        "Whole groups go to one split only: 70 percent for training, 15 for validation and 15 for test.",
    ]),
    dict(act=3, kind="compare", data=dict(
        heading="Test contracts whose clone is also in training",
        left=["Random split", "58.5%"], right=["Clone-cluster split", "0.0%"],
        source="docs/dedup_report.md",
    ), lines=[
        "Why bother? With a plain random split, 58.5 percent of test contracts have a clone in the training set. With our cluster-aware split, that number is zero.",
    ]),
    dict(act=3, kind="recap", data=dict(text="Split by clone group, so the test set is genuinely new code."),
         lines=["So the test set is genuinely new code."]),

    # ------------------------------------------------------------------ Act 4
    dict(act=4, kind="pipeline", data=dict(
        stages=[
            ["Clean", "Comments removed, code turned into tokens"],
            ["TF-IDF", "1- to 3-token phrases, 20,000 features"],
            ["Six models", "Baseline, LogReg, Tree, Forest, kNN (SVD-512), MLP 512-128"],
            ["Thresholds", "One alert threshold per family, tuned for F2 on validation"],
            ["Freeze", "git tag model-v1, then test and SmartBugs"],
        ],
        step_map=[0, 1, 2, 3, 4],
        source="config.yaml · reports/tables/validation_grid.csv",
    ), lines=[
        "Each contract is cleaned first: comments are removed and the code becomes a stream of tokens.",
        "We turn them into TF-IDF features over one- to three-token phrases, 20,000 in all, plus a 512-dimension SVD version for the distance-based model.",
        ("We compare six models on the same features: a majority baseline, logistic regression, a decision tree, a random forest, k-nearest neighbours, and a neural network.",
         "We compare six models on the same features: a majority baseline, logistic regression, a decision tree, a random forest, k nearest neighbours, and a neural network."),
        "Settings are chosen on validation with seed 42, and each family gets its own alert threshold, tuned for F2 so a missed bug costs more than a false alarm.",
        "Then the model is frozen under a git tag, model-v1, before we look at the test set or SmartBugs.",
    ]),
    dict(act=4, kind="v2", data=dict(
        heading="An honest correction: model-v2",
        found="42 SmartBugs contracts also occur in the Dataset A training pool",
        action="model-v2: same settings, retrained without those clone groups (46 contracts)",
        v1=["model-v1", "0.846"], v2=["model-v2", "0.839"],
        metric="Validation macro PR-AUC (MLP)",
        note="model-v1 SmartBugs results are also reported on the 51 confirmed contracts with no overlap",
        source="README.md · reports/tables/model_selection_val.csv · reports/tables/v2/model_selection_val.csv",
    ), lines=[
        "One honest correction. A review found that 42 SmartBugs contracts also appear in our training pool.",
        "So we trained model-v2 with the same settings after removing those clone groups, 46 contracts in total.",
        ("On validation the change is small: macro PR-AUC 0.846 for v1 and 0.839 for v2. We also report v1's SmartBugs results on contracts with no overlap.",
         "On validation the change is small: macro P R A U C 0.846 for v1 and 0.839 for v2. We also report v1's SmartBugs results on contracts with no overlap."),
    ]),
    dict(act=4, kind="recap", data=dict(text="Six models, thresholds tuned on validation, frozen before testing."),
         lines=["Six models, tuned on validation, frozen before testing."]),

    # ------------------------------------------------------------------ Act 5
    dict(act=5, kind="model_bars", data=dict(
        heading="Held-out test split (n = 9,759): macro PR-AUC with 95% bootstrap interval",
        rows=[
            ["MLP neural network", 0.8621, 0.811, 0.889],
            ["Logistic regression", 0.8365, 0.785, 0.866],
            ["Random forest", 0.8195, 0.747, 0.856],
            ["K-nearest neighbours", 0.6972, 0.605, 0.746],
            ["Decision tree", 0.5842, 0.482, 0.647],
            ["Majority baseline", 0.2271, 0.193, 0.261],
        ],
        leak=[["MLP", 0.8621, 0.9083], ["Random forest", 0.8195, 0.9094]],
        source="reports/tables/e1_test_summary.csv · reports/tables/e2_leakage.csv",
    ), lines=[
        ("On the held-out test split, the neural network leads with a macro PR-AUC of 0.862.",
         "On the held-out test split, the neural network leads with a macro P R A U C of 0.862."),
        "Logistic regression follows at 0.837, and the majority baseline sits at 0.227.",
        ("A random split would have flattered every model: the network's PR-AUC would rise to 0.908, and the random forest's by 0.09.",
         "A random split would have flattered every model: the network's P R A U C would rise to 0.908, and the random forest's by 0.09."),
    ]),
    dict(act=5, kind="smartbugs", data=dict(
        heading="SmartBugs Curated (human labels) · MLP",
        stats=[
            ["62.6%", "recall, confirmed families", "91 contracts"],
            ["52.9%", "recall, no overlap with training", "51 contracts"],
            ["28.8%", "false-alarm rate on clean test contracts", "2,834 contracts"],
        ],
        per_class=[["Reentrancy", 0.8710, 31], ["Bad randomness", 0.6250, 8], ["Unchecked calls", 0.4808, 52]],
        source="reports/tables/e3_summary.csv · reports/tables/e3_smartbugs_recall.csv",
    ), lines=[
        "On SmartBugs, the human-labelled benchmark, the network finds 62.6 percent of contracts in the confirmed families, and 52.9 percent of the 51 with no training overlap.",
        "On clean test contracts, it raises a false alarm 28.8 percent of the time. That is the price of tuning for recall.",
        "Reentrancy is its strongest family on SmartBugs, at 87.1 percent recall. Unchecked low-level calls is the weakest, at 48.1 percent.",
    ]),
    dict(act=5, kind="hitrate", data=dict(
        heading="Does the top-ranked line point at the real bug? (SmartBugs, confirmed families, 91 contracts)",
        rows=[["Top 1 line", 0.8352, 0.0453], ["Top 3 lines", 0.9341, 0.1317]],
        source="reports/tables/e3b_hit_rate.csv",
    ), lines=[
        "Explanations matter too. For confirmed families, the line the model ranks first is an annotated vulnerable line in 83.5 percent of contracts, and the top three lines contain one in 93.4 percent.",
        "Picking lines at random would score 4.5 and 13.2 percent.",
    ]),
    dict(act=5, kind="split", data=dict(
        heading="Expected label vs model output",
        cases=[
            dict(title="Success · reentrancy/etherstore.sol", file="data/raw/smartbugs-curated/dataset/reentrancy/etherstore.sol",
                 window=[20, 30], expected=27, model_top=27, score="99.7%", flagged=True),
            dict(title="Failure · bad_randomness/old_blockhash.sol", file="data/raw/smartbugs-curated/dataset/bad_randomness/old_blockhash.sol",
                 window=[28, 38], expected=35, model_top=35, score="0.0%", flagged=False),
        ],
        step_map=[0, 0, 1, 1],
        source="reports/tables/e5_case_studies.json",
    ), lines=[
        "Here is the expected label beside the model's output. In SmartBugs' EtherStore contract, the human annotation marks line 27.",
        "The model scores reentrancy at 99.7 percent, and its top line is line 27.",
        "And here is a failure. In old blockhash, the bad-randomness bug is annotated on line 35. The model even ranks that line first, but it scores the family at zero, so the contract is not flagged.",
        "Weak labels and unfamiliar patterns cause misses like this, which is exactly why this is triage, not an audit.",
    ]),
    dict(act=5, kind="latency", data=dict(
        heading="Speed on the six demo contracts",
        stats=[["59-65 ms", "one prediction (warm)"], ["123-163 ms", "line explanation"], ["446 ms", "cold start: load all model files"]],
        source="reports/tables/e5_latency.csv",
    ), lines=[
        "And it is fast: one prediction takes 59 to 65 milliseconds on our demo contracts, and the line explanation takes under 200 milliseconds.",
    ]),
    dict(act=5, kind="recap", data=dict(text="Test PR-AUC 0.862. On SmartBugs, the top 3 lines hit the real bug in 93.4% of confirmed contracts."),
         lines=["Strong on held-out data, honest about its misses."]),

    # ------------------------------------------------------------------ Act 6
    dict(act=6, kind="clip", data=dict(caption_badge="Live app · frozen model-v1 · real values"), lines=[
        ("Now the live app, running from our repository with the frozen model.", None, ["empty_state_ready", -1.5, 4.0]),
        ("We pick the BlockLottery sample from the sidebar and press Analyse.", None, ["empty_state_ready", 3.0, "analyse_clicked_1", 1.0]),
        ("Within a few seconds the result is in. Critical risk, with three of seven families flagged.", None, ["results_ready_1", -0.6, "summary_in_view_1", 3.5]),
        ("Bad randomness scores 100 percent against an alert threshold of 27.6 percent.", None, ["families_in_view_1", 0.0, "families_in_view_1", 4.5]),
        ("Each card shows the score, the alert threshold, the margin and the test PR-AUC. The dashed line marks the threshold.",
         "Each card shows the score, the alert threshold, the margin and the test P R A U C. The dashed line marks the threshold.",
         ["families_in_view_1", 2.2, "families_in_view_1", 5.0]),
        ("For bad randomness, no single line changes the score by 0.01: the score is saturated, and the app says so rather than inventing an explanation.", None,
         ["lines_in_view_1", -0.2, "lines_in_view_1", 2.8]),
        ("Below are the three most similar training contracts. One of them, called Lottery, was also labelled bad randomness.", None,
         ["similar_in_view_1", -0.5, "similar_in_view_1", 3.5]),
        ("Results export as Markdown or JSON, each with a timestamp and the disclaimer.", None, ["export_in_view_1", -0.3, "export_in_view_1", 3.0]),
        ("Now a contract we paste in ourselves: a shared wallet that sends Ether before updating the balance, and checks tx.origin.",
         "Now a contract we paste in ourselves: a shared wallet that sends Ether before updating the balance, and checks T X dot origin.",
         ["back_to_editor", 0.0, "analyse_clicked_2", 0.8]),
        ("Access control scores 100 percent and reentrancy 49.2 percent, both above their thresholds.", None, ["summary_in_view_2", 0.0, "families_in_view_2", 4.0]),
        ("The line view puts the tx.origin check first: removing that one line drops the access-control score by 0.317.",
         "The line view puts the T X dot origin check first: removing that one line drops the access control score by 0.317.",
         ["code_in_view_2", 0.0, "code_in_view_2", 4.0]),
    ]),
    dict(act=6, kind="tryit", data=dict(
        heading="Try it yourself",
        steps=["git clone https://github.com/tlhaasami/muhafix-sol", "Windows: double-click run.bat", "Linux, macOS or WSL: bash run.sh", "Open http://localhost:8501"],
    ), lines=[
        "Try it yourself: clone the repository, then double-click run.bat on Windows or run bash run.sh on Linux, and open localhost 8501.",
    ]),
    dict(act=6, kind="recap", data=dict(text="Real app, real values: risk, families, lines, neighbours, export."),
         lines=["Real app, real values."]),

    # ------------------------------------------------------------------ Act 7
    dict(act=7, kind="team", data=dict(
        members=[
            ["Talha Sami", "24I-3118", "Phase 1", "Data foundation and feature pipeline"],
            ["Sohaib", "24I-3108", "Phase 2", "Modelling, tuning and evaluation"],
            ["Shaiman", "24I-3074", "Phase 3", "Explainability, Streamlit app and delivery"],
        ],
        source="README.md",
    ), lines=[
        "Who did what. Talha Sami built the data foundation and the feature pipeline.",
        "Sohaib did the modelling, tuning and evaluation.",
        "Shaiman built the explainability, the Streamlit app and the delivery.",
    ]),
    dict(act=7, kind="limits", data=dict(
        left_head="Limitations", left=[
            "Labels come from Slither, so its blind spots carry over",
            "No training labels for integer overflow, denial of service or front-running",
            "A low-risk result never proves a contract is safe",
        ],
        right_head="Next steps", right=[
            "Finish the model-v2 test and SmartBugs evaluation",
            "Add labels from sources beyond Slither",
            "Try models that read code structure, not only token phrases",
        ],
        step_map=[0, 1, 2, 3],
    ), lines=[
        "Our limitations are real. Training labels come from Slither, so its blind spots carry over.",
        "Integer overflow, denial of service and front-running have no matching training labels, and a low-risk result never proves a contract is safe.",
        "Next, we would evaluate model-v2 on test and SmartBugs, add labels beyond Slither, and try models that read code structure.",
    ]),
    dict(act=7, kind="end", hold=3.5, data=dict(
        title="Muhafiz.sol", repo="github.com/tlhaasami/muhafix-sol",
        credit="Music: Sascha Ende, ende.app (CC BY 4.0)",
    ), lines=[
        ("Muhafiz.sol is a first-pass guardian, not a certificate. Thank you for watching.",
         "Muhafiz dot sol is a first-pass guardian, not a certificate. Thank you for watching."),
    ]),
]


def normalised():
    """Yield scenes with every line as a dict {text, say, clip}."""
    out = []
    for i, sc in enumerate(SCENES):
        lines = []
        for ln in sc["lines"]:
            if isinstance(ln, str):
                lines.append({"text": ln, "say": ln, "clip": None})
            else:
                text = ln[0]
                say = ln[1] if len(ln) > 1 and ln[1] else text
                clip = ln[2] if len(ln) > 2 else None
                lines.append({"text": text, "say": say, "clip": clip})
        out.append({**sc, "id": i, "lines": lines})
    return out
