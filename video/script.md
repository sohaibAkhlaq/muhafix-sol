# Muhafiz.sol implementation video: narration script

Total length 7:52 (472.5 s). Voice: Microsoft Hazel (en-GB) via Windows speech, rate +2. Captions in `captions.srt` are generated from these exact sentences.

## 0:00 · Act 1: Hook

*Visual: `code_hook` (0:00-0:35)*

- **0:00** Here is a short lottery contract written in Solidity.
- **0:03** Players pay for a ticket, and one of them wins the whole balance.
- **0:07** Before we go on: could you spot the bug in a code review? Pause here and look for five seconds.  *(hold 5 s)*
- **0:18** Here it is. The winner is picked from block timestamp and block difficulty, values that a miner can see and can influence.
- **0:25** Muhafiz.sol, our AI2002 project, flags this as bad randomness, and the model's prediction on this contract takes about 65 milliseconds.

*Visual: `title` (0:35-0:42)*

- **0:35** Muhafiz means guardian in Urdu. This is our implementation, from data to a working app.

## 0:42 · Act 2: The problem

*Visual: `bullets` (0:42-1:00)*

- **0:42** Smart contracts are programs that hold and move real money on Ethereum.
- **0:46** Once deployed, their code is very hard to change, so a bug that slips through can be exploited by anyone.
- **0:52** Professional audits are the right answer, but they take time and money.
- **0:56** And many students and small teams ship code without one.

*Visual: `outputs` (1:00-1:24)*

- **1:00** Our goal is not to replace the auditor. It is triage: point a human at the riskiest code first.
- **1:07** Given Solidity source, the system scores seven weakness families, gives an overall risk level, finds the lines behind each score, and retrieves similar known contracts.
- **1:17** Every prediction comes from models we trained ourselves. No rule-based analyser runs when the app makes a prediction.

*Visual: `recap` (1:24-1:27)*

- **1:24** In short: triage, not audit.

## 1:27 · Act 3: Data

*Visual: `datasets` (1:27-1:48)*

- **1:28** We use two datasets with two different jobs.
- **1:31** Dataset A, the Slither Audited Smart Contracts set, trains the model. Its labels come from the Slither analyser, so they are weak, tool-generated labels.
- **1:40** Dataset B, SmartBugs Curated, has human annotations down to the line, and is used only as an external test.

*Visual: `funnel` (1:48-2:12)*

- **1:48** We start from about 120 thousand contracts.
- **1:52** Exact de-duplication removes 46 percent of them as copies, leaving about 65 thousand unique contracts.
- **1:59** Then MinHash with locality-sensitive hashing links near-duplicates into about 31 thousand clone groups.
- **2:05** Whole groups go to one split only: 70 percent for training, 15 for validation and 15 for test.

*Visual: `compare` (2:12-2:24)*

- **2:13** Why bother? With a plain random split, 58.5 percent of test contracts have a clone in the training set. With our cluster-aware split, that number is zero.

*Visual: `recap` (2:24-2:27)*

- **2:24** So the test set is genuinely new code.

## 2:27 · Act 4: Method

*Visual: `pipeline` (2:27-3:09)*

- **2:28** Each contract is cleaned first: comments are removed and the code becomes a stream of tokens.
- **2:33** We turn them into TF-IDF features over one- to three-token phrases, 20,000 in all, plus a 512-dimension SVD version for the distance-based model.
- **2:43** We compare six models on the same features: a majority baseline, logistic regression, a decision tree, a random forest, k-nearest neighbours, and a neural network.
- **2:53** Settings are chosen on validation with seed 42, and each family gets its own alert threshold, tuned for F2 so a missed bug costs more than a false alarm.
- **3:02** Then the model is frozen under a git tag, model-v1, before we look at the test set or SmartBugs.

*Visual: `v2` (3:09-3:36)*

- **3:09** One honest correction. A review found that 42 SmartBugs contracts also appear in our training pool.
- **3:16** So we trained model-v2 with the same settings after removing those clone groups, 46 contracts in total.
- **3:22** On validation the change is small: macro PR-AUC 0.846 for v1 and 0.839 for v2. We also report v1's SmartBugs results on contracts with no overlap.

*Visual: `recap` (3:36-3:40)*

- **3:36** Six models, tuned on validation, frozen before testing.

## 3:40 · Act 5: Results

*Visual: `model_bars` (3:40-4:04)*

- **3:41** On the held-out test split, the neural network leads with a macro PR-AUC of 0.862.
- **3:47** Logistic regression follows at 0.837, and the majority baseline sits at 0.227.
- **3:54** A random split would have flattered every model: the network's PR-AUC would rise to 0.908, and the random forest's by 0.09.

*Visual: `smartbugs` (4:04-4:35)*

- **4:04** On SmartBugs, the human-labelled benchmark, the network finds 62.6 percent of contracts in the confirmed families, and 52.9 percent of the 51 with no training overlap.
- **4:16** On clean test contracts, it raises a false alarm 28.8 percent of the time. That is the price of tuning for recall.
- **4:24** Reentrancy is its strongest family on SmartBugs, at 87.1 percent recall. Unchecked low-level calls is the weakest, at 48.1 percent.

*Visual: `hitrate` (4:35-4:54)*

- **4:35** Explanations matter too. For confirmed families, the line the model ranks first is an annotated vulnerable line in 83.5 percent of contracts, and the top three lines contain one in 93.4 percent.
- **4:49** Picking lines at random would score 4.5 and 13.2 percent.

*Visual: `split` (4:54-5:28)*

- **4:54** Here is the expected label beside the model's output. In SmartBugs' EtherStore contract, the human annotation marks line 27.
- **5:03** The model scores reentrancy at 99.7 percent, and its top line is line 27.
- **5:09** And here is a failure. In old blockhash, the bad-randomness bug is annotated on line 35. The model even ranks that line first, but it scores the family at zero, so the contract is not flagged.
- **5:22** Weak labels and unfamiliar patterns cause misses like this, which is exactly why this is triage, not an audit.

*Visual: `latency` (5:28-5:39)*

- **5:29** And it is fast: one prediction takes 59 to 65 milliseconds on our demo contracts, and the line explanation takes under 200 milliseconds.

*Visual: `recap` (5:39-5:43)*

- **5:39** Strong on held-out data, honest about its misses.

## 5:43 · Act 6: Live demo

*Visual: `clip` (5:43-6:53)*

- **5:43** Now the live app, running from our repository with the frozen model.
- **5:47** We pick the BlockLottery sample from the sidebar and press Analyse.
- **5:51** Within a few seconds the result is in. Critical risk, with three of seven families flagged.
- **5:56** Bad randomness scores 100 percent against an alert threshold of 27.6 percent.
- **6:02** Each card shows the score, the alert threshold, the margin and the test PR-AUC. The dashed line marks the threshold.
- **6:10** For bad randomness, no single line changes the score by 0.01: the score is saturated, and the app says so rather than inventing an explanation.
- **6:19** Below are the three most similar training contracts. One of them, called Lottery, was also labelled bad randomness.
- **6:26** Results export as Markdown or JSON, each with a timestamp and the disclaimer.
- **6:31** Now a contract we paste in ourselves: a shared wallet that sends Ether before updating the balance, and checks tx.origin.
- **6:38** Access control scores 100 percent and reentrancy 49.2 percent, both above their thresholds.
- **6:45** The line view puts the tx.origin check first: removing that one line drops the access-control score by 0.317.

*Visual: `tryit` (6:53-7:04)*

- **6:54** Try it yourself: clone the repository, then double-click run.bat on Windows or run bash run.sh on Linux, and open localhost 8501.

*Visual: `recap` (7:04-7:07)*

- **7:05** Real app, real values.

## 7:07 · Act 7: Close

*Visual: `team` (7:07-7:20)*

- **7:08** Who did what. Talha Sami built the data foundation and the feature pipeline.
- **7:13** Sohaib did the modelling, tuning and evaluation.
- **7:16** Shaiman built the explainability, the Streamlit app and the delivery.

*Visual: `limits` (7:20-7:43)*

- **7:21** Our limitations are real. Training labels come from Slither, so its blind spots carry over.
- **7:27** Integer overflow, denial of service and front-running have no matching training labels, and a low-risk result never proves a contract is safe.
- **7:35** Next, we would evaluate model-v2 on test and SmartBugs, add labels beyond Slither, and try models that read code structure.

*Visual: `end` (7:43-7:52)*

- **7:43** Muhafiz.sol is a first-pass guardian, not a certificate. Thank you for watching.
