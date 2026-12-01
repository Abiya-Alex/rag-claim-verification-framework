# PROJECT MAP — Architecture, Artefacts and Dependency Chain

Historical map of the full academic bundle; many referenced artefacts are intentionally absent from this compact portfolio. This document explains how the material relates, how to read any phase folder, and how each reported result traces back to the file that produced it.

---

## 1. Where things live

| Location | Contents | Produced by | Consumed by |
|---|---|---|---|
| `Code/notebooks/` | 63 notebooks — the entire implementation. There is no separate runnable application. | — | — |
| `Code/notebooks/archive/` | 5 superseded development notebooks | — | — |
| `Code/DEMO_CODE.ipynb` | End-to-end demonstration on the independent 30-claim FEVER population | — | — |
| `Code/notebooks/figureschapter5.ipynb` | Regenerates Figures 5.1–5.4 from frozen artefacts | — | Report Chapter 5 |
| `Additional_Info/experiments-…zip` | Every formal phase (`phase_8a` → `phase_21c`) and all supplementary studies | notebooks 08A onward | downstream phases and the report |
| `Additional_Info/src-…zip` | Segmentation, factuality classification, decomposition and Pydantic schemas, written to disk by notebooks 03–07 | 03, 04, 05, 06, 07 | 06, 07, 08A; thereafter superseded by frozen per-phase copies |
| `Additional_Info/outputs-…zip` | Phase 3–7 development probes and the SHA-256-keyed decomposition call cache | 03–07 | development evidence only |
| `Additional_Info/logs-…zip` | Phase 3–6 completion records, E01 experiment record, early failure log | 03–08A | — |
| `Additional_Info/docs-…zip` | Phase 8A development pilot protocol; implementation version history | — | — |
| `Additional_Info/superseded_pre_freeze-…zip` | One quarantined population build, `s06b_self_contaminated_20260830T165505Z` | S06B, first attempt | nothing — retained as an audit record |

Frozen prompts, schemas and rule configurations are inside the experiment artefacts rather than in a separate configuration folder. The operational decomposition prompt is `phase_10b/frozen_module/integrated_decomposition_prompt_v1.2.txt`; the operational sufficiency rule is `supplementary_s05b/inputs/s05b_frozen_rule_configuration.json`; the decision contract is `phase_21a/inputs/phase21a_frozen_decision_contract.json`.

---

## 2. How to read any phase folder

Every phase directory has the same internal shape, and the shape encodes the protocol:

```
experiments/phase_NN?/
├── inputs/                     frozen, byte-identical copies of what this phase consumed
│   └── sealed/                 gold labels the inference code cannot read
├── working/                    candidate artefacts produced before the freeze gate
├── manual_review/              review template + researcher-completed CSV
├── results/                    formal outputs — metrics, traces, summaries
├── logs/                       per-example execution status (resumability)
├── phaseNN_preparation_manifest.json    state before the review gate
├── phaseNN_freeze_manifest.json         SHA-256 of every artefact at freeze
├── FROZEN_FOR_<next stage>.txt          handoff marker
└── PHASENN_COMPLETE.txt                 completion marker
```

Three invariants follow:

- **`working/` → review → `inputs/`.** Nothing is frozen until the corresponding review has been completed and machine-validated.
- **A phase reads only its predecessor's `inputs/` and `results/`**, and verifies the recorded hashes before doing anything else. Section 3 or 4 of nearly every phase notebook is that preflight.
- **Sealed gold is opened once**, by the unsealing notebook, after a gold-access receipt has recorded the hash of the predictions that already existed.

### Manifest and receipt types

| File | Records |
|---|---|
| `*_preparation_manifest.json` | Configuration, input hashes, and what was produced before review |
| `*_freeze_manifest.json` | Logical name → absolute path → SHA-256, for every artefact at freeze |
| `*_selection_manifest.json` | Every selected record identifier and the stratification that produced it |
| `*_overlap_report.json` | Proof of zero overlap with earlier populations |
| `phase10b_validation500_preregistration.json` | The decision rule fixed before the held-out run |
| `phase14a_bm25_index_manifest.json`, `phase14b_dense_index_manifest.json` | Complete index build configuration and corpus fingerprint |
| `*_selection_receipt.json` | Seed, ordering key and exclusion outcome of a population draw |
| `*_gold_blind_inference_receipt.json` | Predictions existed and were hashed before labels were touched |
| `*_gold_access_receipt.json` | The moment sealed labels were opened, and the prediction hash at that moment |
| `*_run_summary.json`, `*_execution_manifest.json` | Runtime, API call counts, resumed counts, `run_configuration_fingerprint` |

The `run_configuration_fingerprint` is the single value tying an output set to the configuration that produced it.

---

## 3. Dependency chain

### Stage A — Claim Decomposition Module

```
FEVER labelled_dev
  → 01                    sampling frame
  → 02/03/04/05           src/schemas.py, sentence_segmentation.py,
                          factual_unit_classification.py
  → 06                    src/claim_decomposition.py + outputs/decomposition/v1.0/
  → 07                    outputs/decomposition/phase_7_robustness_tests.json
  → 08A (E01 → E02)       experiments/phase_8a/E01, E02
  → 08B                   phase_8b/frozen_module/          prompt v1.1 + guardrail v1.1
  → 09A                   phase_9a/inputs/validation100_frozen.jsonl + gold
  → 09B                   phase_9b/outputs/, manual scoring
  → 10A                   phase_10a/E03                    prompt v1.2, one bounded change
  → 10B                   phase_10b/frozen_module/         ← FINAL DECOMPOSITION MODULE
  → 11A                   phase_11a/inputs/validation500_sample100_frozen.jsonl
  → 11B                   86/100 acceptance                → Report §5.2.1
  → 11C                   guardrail robustness audit, 15 challenge cases
  → 12A/12B               HotpotQA Stress25, 12.0%         → Report §5.2.1, Table 5.14
```

### Stage B — Retrieval

```
phase_10b frozen module + gold annotations
  → 13A                   candidate retrieval records, two separated tracks
  → 13B                   phase_13b/inputs/*_v1.jsonl      frozen retrieval inputs
  → 13C                   fever_gold_evidence_targets_v1.jsonl, wiki source manifest
  → 14A                   BM25 index (5,416,536 pages) + candidates + metrics
  → 14B                   dense IVF-PQ index + candidates + paired comparison
  → 15A                   six pre-declared conditions → hybrid_rrf__raw_atomic_claim
  → 15B                   Complete@20 = 80.00% on n=85     → Report Table 5.2
  → 16A/16B               HotpotQA native retrieval stress (descriptive)
  → 16C                   phase16c_evidence_aggregation_handoff.json
```

### Stage C — Evidence, NLI, Sufficiency, Conflict

```
phase_16c handoff
  → 17A                   phase17a_standardised_retrieval_candidates.jsonl
  → 17B                   evidence packages + selected passages + retention metrics
  → 18A                   gold / retrieved / MNLI pair populations + input contract
  → 18B                   88.46% / 72.00% / 90.33%         → Report §5.2.3, Table 5.3
  → 18C                   phase18c_nli_verifier_contract.json
  → 19A                   claim-level packages + frozen 40/25/20 assignment + sealed held-out
  → 19B                   deterministic five-code baseline  → Report Table 5.4
  → 19C                   conflict policy: review-only      → Report §5.2.4
  → S05A/S05B/S05C        refined semantic sufficiency, 78.57% on clean reserve
                                                            → Report Table 5.4
```

### Stage D — Calibration, Decision, Evaluation

```
phase_18b evaluation population
  → 20A                   128 rows / 81 groups, feasibility outcome C
  → 20B                   T = 1.3905948912, τ = 0.90        → Report Table 5.5, Figure 5.2
  → 21A                   phase21a_frozen_decision_contract.json
  → 21B                   phase21b_claim_decision_trace.csv (79 claims)
  → 21C                   1/17 acceptance risk, 26.58% coverage → Report Table 5.6
  → S06A                  counterfactual gate ablation      → Report Table 5.8, Figure 5.4
  → S06B/S06C/S06D        independent FEVER n=30, gold-blind → Report Table 5.6
  → S07A/S07BC/S07D       TruthfulQA n=50                   → Report §5.5, Table 5.10
  → C01/C02/C03           B0 / B1 / P comparator            → Report Table 5.9
  → S08                   probability normalisation audit   → Report §4.5
  → S09                   stage timing replay               → Report Table 5.13
  → figureschapter5       Figures 5.1–5.4 from frozen artefacts
```

`DEMO_CODE.ipynb` reproduces the Stage B→D path of S06C in a single notebook.

---

## 4. Result-to-artefact index

| Reported item | Artefact |
|---|---|
| §5.2.1 decomposition 86.0% | `phase_11b/results/phase11b_final_summary.json` |
| §5.2.1 HotpotQA 12.0% | `phase_12b/results/phase12b_hotpotqa_stress_test_summary.json` |
| §5.2.1 70B 24.0% | `supplementary_s01_model70b/s01b_execution/results/s01b_model70b_hotpotqa_stress_test_summary.json` |
| Table 5.2 retrieval | `phase_15b/results/phase15b_final_summary.json`, `phase15b_subgroup_metrics.csv`; development column from `phase_15a/results/phase15a_condition_selection.csv` |
| Table 5.3, Figure 5.1 NLI | `phase_18c/results/phase18c_consolidated_per_class_metrics.csv`, `phase_18b/results/phase18b_confusion_matrices.json` |
| Table 5.4 sufficiency | `phase_19b/results/phase19b_final_summary.json` (baseline); `supplementary_s05c/results/s05c_final_summary.json` (refined and always-direct) |
| §5.2.4 conflict | `phase_19c/results/phase19c_final_summary.json` |
| Table 5.5, Figure 5.2 calibration | `phase_20b/results/phase20b_final_summary.json`, `phase20b_selective_threshold_curve.csv` |
| Table 5.6 retrospective | `phase_21c/results/phase21c_final_summary.json` |
| Table 5.6 independent | `supplementary/s06d_independent_fever_evaluation/results/s06d_final_summary.json` |
| Table 5.7 retrieval comparison | `phase_15a/results/phase15a_pairwise_comparisons.csv` |
| Table 5.7 NLI comparison | `supplementary_s04a_secondary_nli/results/s04a_comparison_mcnemar.csv`, `s04a_agreement_and_kappa.csv` |
| Table 5.8, Figure 5.4 ablation | `supplementary/s06a_phase21_gate_ablation/results/s06a_gate_ablation_summary.json` |
| Table 5.9 comparator | `supplementary/c03_fever_comparator_evaluation/results/c03_comparator_metrics.csv`, `c03_paired_mcnemar.csv` |
| Table 5.10 external validity | `supplementary/s07d_truthfulqa_outcomes/results/s07d_final_summary.json` |
| Tables 4.1 and 5.11 worked traces | `phase_21b/results/phase21b_claim_decision_trace.csv`, `supplementary/s06c_…/s06c_frozen_prediction_trace.csv` |
| Table 5.13 timing | `supplementary_s09_timing_audit/results/s09_stage_timing_summary.csv` |
| §4.5 probability audit | `supplementary/s08_probability_normalization_audit/results/s08_probability_normalization_audit_result.json` |

---

## 5. Manual review

95 review files across 24 phases, each a paired template and completed CSV. Five families:

| Family | Phases | What the reviewer judges | Affects reported metrics? |
|---|---|---|---|
| Decomposition scoring | 8B, 9B, 10B, 11B, 12B, S01B | Ten binary criteria (atomicity, meaning preservation, coverage, context independence, negation, numerical, temporal, qualifier, reference resolution, unsupported information) → `overall_decision` | **Yes** — source of every acceptance rate |
| Guardrail ablation | 8B, 9B, 11B, 12B, S01B | Raw vs guardrailed output: corrected / partially corrected / neutral / regression | No — all zero; guardrails never fired |
| Trace and mapping audits | 13A, 13C, 14A, 14B, 15A, 15B, 16A, 16B, 17A, 17B, 18B, 19B, 21B | That recorded values match what the code did: ranking matches scores, evidence matches its page, gate order and reason code match the contract | No — integrity checks |
| Gold annotation | 9A, 11A, 12A, 19A, S05A | Creates the reference labels, including the sufficiency rubric | **Yes** |
| Outcome audits | 18A, 21C, S03A, S04A, S06D, S07D | Post-outcome inspection; the 21C audit is constructed to include every incorrect acceptance | **Yes** |

All adjudication was performed by a single researcher. No inter-rater reliability statistic is therefore available. The constraints applied are rubric fixity prior to data generation, machine-verified immutable columns, and required reviewer notes; this limitation is stated in the dissertation.

---

## 6. Evaluation populations and independence

| Track | Population | n | Independence |
|---|---|---|---|
| Claim decomposition | FEVER Validation500 Sample100 | 100 | Independent held-out; module frozen before sampling |
| Retrieval | FEVER held-out claims | 85 | Independent; zero overlap with the 103-claim selection set |
| NLI | gold / retrieved / MNLI | 78 / 50 / 300 | In-domain competence and pipeline-condition tracks |
| Sufficiency | clean reserve | 14 | One-time evaluation on an untouched sealed reserve |
| Calibration | claim-grouped operational rows | 128 / 81 groups | Internal out-of-fold; all records had prior use |
| Integrated decision | development + spent held-out + reserve | 79 | Retrospective, non-independent by construction |
| Independent end-to-end | balanced unused FEVER | 30 | Fully independent; freeze–seal–predict–unseal |
| External validity | category-stratified TruthfulQA | 50 | Independent, under domain shift |
| Retrospective comparator | shared S06B/S06C population | 30 | Retrospective; specified after unsealing |

Decision-trace completeness was 159/159 across the three end-to-end evaluations.
