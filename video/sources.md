# Fact-check table: every claim in the video and where it comes from

Every number shown or spoken was read from the file in the right-hand column
(paths relative to the repository root). Live-run values were read from the
running app's page during the recorded demo (`video/captures/run_log.txt`).
Rounded spoken figures ("about 120 thousand") are shown exactly on screen.

## Act 1: Hook

| Claim (screen or narration) | Value | Source |
|---|---|---|
| Lottery contract shown | lines 3-25 of the sample | `app/sample_contracts/04_weak_randomness_lottery.sol` |
| Bug line | line 15: `keccak256(abi.encodePacked(block.timestamp, block.difficulty, ...))` | same file |
| Bad randomness score / flagged | 100.0%, Flagged | live run, `video/captures/run_log.txt` (run 1) |
| "takes about 65 milliseconds" / "64.6 ms (warm median)" | 64.55 ms | `reports/tables/e5_latency.csv`, row `04_weak_randomness_lottery.sol`, `warm_predict_ms_median` |
| Muhafiz = guardian in Urdu | | `README.md` |
| Course, group, members | AI2002, Fall 2026, Group 39; Talha Sami, Sohaib, Shaiman | `README.md` |

## Act 2: The problem

| Claim | Value | Source |
|---|---|---|
| General statements (contracts hold money, hard to change, audits cost time and money) | qualitative, no figures | general background; no statistics are claimed |
| Seven weakness families | 7 | `models/label_map.json` (`target_classes`) |
| Risk levels low / medium / high / critical | | `app/components.py` (`RISK_STYLE`), `src/predict.py` |
| Three similar contracts | k = 3 | `app/app.py` (`pred.similar(source, k=3)`) |
| "No rule-based analyser runs at prediction time" | | `README.md` |

## Act 3: Data

| Claim | Value | Source |
|---|---|---|
| Dataset A = Slither Audited Smart Contracts (Rossini, 2022), weak tool labels | | `README.md` (Data table) |
| Dataset B = SmartBugs Curated, human line annotations, external test only | | `README.md` (Data table) |
| Raw contracts ("about 120 thousand") | 120,608 | `reports/tables/dataset_funnel.csv` (`rows_in_raw_shards`) |
| After filtering | 120,510 | `reports/tables/dataset_funnel.csv`, `docs/dedup_report.md` |
| Exact duplicates removed ("46 percent") | 55,452 (46.0%) | `docs/dedup_report.md` |
| Unique contracts ("about 65 thousand") | 65,058 | `reports/tables/dataset_funnel.csv` (`after_exact_deduplication`) |
| Clone groups ("about 31 thousand"); MinHash + LSH, Jaccard >= 0.8 | 31,186 | `docs/dedup_report.md` |
| Split 70 / 15 / 15; train / validation / test sizes | 45,540 / 9,759 / 9,759 | `docs/dedup_report.md` |
| Random split: share of held-out contracts with a clone in train | 58.5% | `docs/dedup_report.md` |
| Cluster-aware split: same share | 0.0% | `docs/dedup_report.md` |

## Act 4: Method

| Claim | Value | Source |
|---|---|---|
| TF-IDF over 1- to 3-token phrases, 20,000 features | `ngram_range: [1, 3]`, `max_features: 20000` | `config.yaml` |
| 512-dimension SVD for the distance-based model (kNN) | `svd_components: 512` | `config.yaml`; `src/report_part2.py` model table |
| Six model families | prior, logreg, tree, forest, knn, mlp | `reports/tables/e1_test_summary.csv` |
| MLP architecture 20,000 -> 512 -> 128 -> 7 | | `app/app.py` About tab, `docs/model_card.md` |
| Settings chosen on validation, seed 42 | `random_seed: 42` | `config.yaml`, `README.md`, `reports/tables/validation_grid.csv` |
| Per-family alert threshold tuned for F2 | | `reports/tables/thresholds_val.csv`, `src/predict.py` |
| Frozen under git tag model-v1 before test / SmartBugs | | `README.md` (Reproduce) |
| SmartBugs overlap found | 42 contracts | `README.md` (model-v2 section) |
| model-v2 removed overlapping clone groups | 46 contracts | `README.md` (model-v2 section) |
| Validation macro PR-AUC, MLP, model-v1 | 0.846 (0.84607) | `reports/tables/model_selection_val.csv` |
| Validation macro PR-AUC, MLP, model-v2 | 0.839 (0.83929) | `reports/tables/v2/model_selection_val.csv` |
| v1 SmartBugs results also reported on 51 no-overlap contracts | 51 | `reports/tables/e3_summary.csv` (`smartbugs_confirmed_contracts_no_overlap`) |

## Act 5: Results

| Claim | Value | Source |
|---|---|---|
| Test split size | 9,759 | `docs/dedup_report.md` |
| MLP test macro PR-AUC, 95% bootstrap interval | 0.862 [0.811, 0.889] | `reports/tables/e1_test_summary.csv`; interval level from `src/evaluate.py` (`alpha=0.05`) |
| Logistic regression / random forest / kNN / tree / majority | 0.837 / 0.820 / 0.697 / 0.584 / 0.227 (with intervals) | `reports/tables/e1_test_summary.csv` |
| Random-split PR-AUC, MLP | 0.908 | `reports/tables/e2_leakage.csv` (`random_test_macro_pr_auc`) |
| Random forest inflation ("by 0.09"); random-split value | +0.0899; 0.909 | `reports/tables/e2_leakage.csv` |
| SmartBugs recall, confirmed families, MLP | 62.6% (91 contracts = 52 + 31 + 8) | `reports/tables/e3_summary.csv`; counts from `reports/tables/e3_smartbugs_recall.csv` |
| SmartBugs recall, no overlap with training | 52.9% (51 contracts) | `reports/tables/e3_summary.csv` |
| False-alarm rate on clean test contracts | 28.8% (2,834 contracts) | `reports/tables/e3_summary.csv` |
| Recall: reentrancy / bad randomness / unchecked calls | 87.1% (31) / 62.5% (8) / 48.1% (52) | `reports/tables/e3_smartbugs_recall.csv` (primary model, written by `src/run_experiments.py`) |
| Line hit rate, confirmed families: top 1 / top 3 | 83.5% / 93.4% | `reports/tables/e3b_hit_rate.csv` (`strict@1`, `strict@3`) |
| Random-line baseline: top 1 / top 3 | 4.5% / 13.2% | `reports/tables/e3b_hit_rate.csv` (`random@1`, `random@3`) |
| Success case: etherstore.sol, annotated line 27, score 99.7%, top line 27 | | `reports/tables/e5_case_studies.json`; code from `data/raw/smartbugs-curated/dataset/reentrancy/etherstore.sol` |
| Failure case: old_blockhash.sol, annotated line 35, score 0.0%, top-ranked line 35, not flagged | | `reports/tables/e5_case_studies.json`; code from `data/raw/smartbugs-curated/dataset/bad_randomness/old_blockhash.sol` |
| Warm prediction 59-65 ms on the six demo contracts | 59.3-64.6 ms | `reports/tables/e5_latency.csv` (`warm_predict_ms_median`) |
| Line explanation 123-163 ms ("under 200 milliseconds") | 122.8-163.5 ms | `reports/tables/e5_latency.csv` (`explain_ms`) |
| Cold start | 446 ms | `reports/tables/e5_latency.csv` (`cold start: load all model files`) |

## Act 6: Live demo (values as displayed by the app)

| Claim | Value | Source |
|---|---|---|
| BlockLottery: critical risk, 3 of 7 families flagged | | `video/captures/run_log.txt` (run 1) |
| Bad randomness 100.0% vs alert threshold 27.6% | | `video/captures/run_log.txt` (run 1) |
| No single line changes the bad-randomness score by >= 0.01 | top line 15 drops it by 0.004 | app caption; checked with `src/explain.py` (`run_log.txt`) |
| Similar contract "Lottery", labelled bad randomness | similarity 68.2% | `video/captures/run_log.txt` (run 1) |
| Export as Markdown or JSON with timestamp and disclaimer | | `app/components.py` (`report_markdown`, `report_json`) |
| Pasted SharedWallet: access control 100.0%, reentrancy 49.2%, both flagged | | `video/captures/run_log.txt` (run 2) |
| tx.origin line ranked first; removing it drops access control by 0.317 | line 21 | `video/captures/run_log.txt` (run 2) |
| Try it yourself: `run.bat` / `bash run.sh`, http://localhost:8501 | | `README.md` (Quick start) |

## Act 7: Close

| Claim | Value | Source |
|---|---|---|
| Talha Sami: Phase 1, data foundation and feature pipeline (24I-3118) | | `README.md` |
| Sohaib: Phase 2, modelling, tuning and evaluation (24I-3108) | | `README.md` |
| Shaiman: Phase 3, explainability, Streamlit app and delivery (24I-3074) | | `README.md` |
| Labels come from Slither; no labels for overflow, DoS, front-running; low risk is not proof of safety | | `docs/model_card.md`, `app/app.py` About tab, `models/label_map.json` (`smartbugs_category_mapping`) |
| Next steps (model-v2 test and SmartBugs evaluation; labels beyond Slither; structure-aware models) | proposals | `README.md` (model-v2 commands not yet run for test/SmartBugs: `reports/tables/v2/` has validation tables only) |
| Repository | github.com/tlhaasami/muhafix-sol | `README.md` |
| Disclaimer text | | `app/components.py` (`DISCLAIMER`) |
| Music credit | Sascha Ende, ende.app, CC BY 4.0 | brag skill `assets/music/README.md` |

## Discrepancies found while checking

* The brief asked for "SVD-512" features in general. In this project SVD-512 feeds only the kNN model; the
  MLP reads the 20,000 TF-IDF features directly, and the app's similar-contract search uses a separate
  256-dimension index (`src/predict.py`, `SIMILAR_DIMS = 256`). The narration attributes the 512-dimension SVD to the distance-based model only.
* No README number disagrees with `reports/tables/`. The README describes model-v2 but its test and
  SmartBugs tables are not in the repository, so the video compares v1 and v2 on validation only.
