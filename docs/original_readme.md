> Historical documentation of the full academic bundle, not the contents of this checkout.\n\n# README — Lightweight Verification Framework for Retrieval-Augmented Generation

**Author:** Abiya Alex
**Dissertation report:** `THESIS_REPORT_ABIYA_ALEX.pdf` 
**Implementation:** Python in Google Colab, project root `/content/drive/MyDrive/MSc_Thesis_RAG_Verification`

This bundle contains the complete implementation and all frozen experimental artefacts. The companion file `PROJECT_MAP.md` gives the folder-by-folder architecture, the dependency chain, and an index mapping every reported result to the file that produced it.

---

## 1. Bundle layout

```
Code_And_Additional_Info/
├── README.md                  this file
├── PROJECT_MAP.md             architecture, dependency chain, result index
├── Code/
│   ├── DEMO_CODE.ipynb        runnable end-to-end demonstration
│   └── notebooks/             63 notebooks — the implementation
│       └── archive/           5 superseded development notebooks
│                              (DEMO_CODE.ipynb sits at Code/ root, not in notebooks/)
└── Additional_Info/           frozen artefacts and supporting material (zipped)
    ├── experiments-…zip       all phase and supplementary experiment artefacts
    ├── src-…zip               module scaffolding written by notebooks 03–07
    ├── outputs-…zip           Phase 3–7 development outputs and call cache
    ├── logs-…zip              phase completion records
    ├── docs-…zip              Phase 8A protocol, implementation version history
    └── superseded_pre_freeze-…zip   one quarantined population build (audit record)
```

**Start with `DEMO_CODE.ipynb`.** It runs the frozen pipeline end to end on the independent 30-claim FEVER population — retrieval, evidence aggregation, targeted NLI, sufficiency, conflict review, calibration and the decision gate — verifying every upstream contract hash and without reading sealed gold labels. It is the shortest path to seeing the system work as one piece.

---

## 2. What the system does

The framework takes a generated response and returns a claim-level, evidence-linked, auditable verification decision. No component is fine-tuned; all learned models are used off the shelf at pinned revisions.

```
response
  → deterministic sentence segmentation
  → factuality classification + atomic claim decomposition   (Llama 3.1 8B, temperature 0, schema-validated JSON)
  → hybrid retrieval                                          (BM25 over SQLite FTS5 + dense FAISS, fused by RRF k=60)
  → evidence aggregation                                      (two-sentence windows, one passage per document, top 5)
  → targeted NLI verification                                 (DeBERTa-v3-base-mnli-fever-anli, 3 hypotheses × 5 passages)
  → three independent signals: cross-passage divergence · evidence sufficiency · calibrated decisiveness
  → conjunctive decision gate                                 (strict priority order)
  → trust-map record
```

Each atomic claim receives exactly one decision and one reason code:

| Decision | Reason code | Condition (evaluated in this order) |
|---|---|---|
| `abstain` | `ABSTAIN_MISSING_INPUT` | required upstream field missing or invalid |
| `abstain` | `ABSTAIN_RETRIEVAL_FAILURE` | retrieval not relevant, or failure detected |
| `abstain_review` | `ABSTAIN_CONFLICT_REVIEW` | cross-passage entailment/contradiction divergence |
| `abstain_or_revise` | `ABSTAIN_INSUFFICIENT_EVIDENCE` | sufficiency code is not `sufficient-direct` |
| `abstain` | `ABSTAIN_LOW_NLI_CONFIDENCE` | calibrated maximum probability < 0.90 |
| `accept_supported` | `ACCEPT_SUPPORTED_DIRECT` | calibrated label is entailment |
| `reject_or_revise` | `REJECT_CONTRADICTED_DIRECT` | calibrated label is contradiction |
| `abstain` | `ABSTAIN_NEUTRAL` | calibrated label is neutral |

The rule is conjunctive: no single component can authorise acceptance, and component confidences are never multiplied into a composite score. Once an earlier condition fires, lower-priority signals are computed but not consulted.

---

## 3. Methodological protocol

Every stage was developed, evaluated and cryptographically frozen before the next was built. Four controls are enforced in code rather than by convention:

1. **Staged freezing.** Each phase writes a `*_freeze_manifest.json` recording the SHA-256 of every artefact. Each downstream phase recomputes those hashes in its preflight section and refuses to proceed on mismatch.
2. **Review gating.** An artefact is created in `working/`, a deterministic sample is emitted to `manual_review/` as a template, the researcher completes the judgement columns, and the notebook machine-verifies that only those columns changed before copying the artefact to `inputs/`.
3. **Freeze–seal–predict–unseal.** Gold labels for confirmation populations are held in `inputs/sealed/`, unreadable by the inference code. Before any sealed file is opened, a gold-access receipt records the hash of the predictions that already existed. These receipts are present in the bundle and can be checked.
4. **Prior-use exclusion.** Population selection for the independent evaluations runs a repository-wide ledger of every previously used claim identifier and NFKC-normalised claim text. Eligibility requires zero overlap on both.

Superseded artefacts are retained rather than deleted, including one discarded population build (`superseded_pre_freeze`) rejected for self-contamination. These files are part of the audit trail.

---

## 4. Headline results

| Component | Population | n | Result | Source artefact |
|---|---|---|---|---|
| Claim decomposition | FEVER Validation500 Sample100, independent | 100 | 86.0% acceptance (Wilson 77.86–91.47) | `phase_11b/results/phase11b_final_summary.json` |
| Claim decomposition | HotpotQA multi-hop stress | 25 | 12.0% acceptance | `phase_12b/results/phase12b_hotpotqa_stress_test_summary.json` |
| Retrieval | FEVER held-out claims | 85 | Complete Evidence Set@20 = 80.00% | `phase_15b/results/phase15b_final_summary.json` |
| NLI verification | gold / retrieved / MNLI | 78 / 50 / 300 | 88.46% / 72.00% / 90.33% | `phase_18c/results/phase18c_consolidated_track_metrics.csv` |
| Sufficiency (refined) | clean reserve, one-time | 14 | 78.57%, macro-F1 0.7681 | `supplementary_s05c/results/s05c_final_summary.json` |
| Calibration | claim-grouped out-of-fold | 128 rows / 81 groups | ECE 0.0699 → 0.0403 at T = 1.3906 | `phase_20b/results/phase20b_final_summary.json` |
| Integrated decision | retrospective | 79 | acceptance risk 1/17, coverage 26.58% | `phase_21c/results/phase21c_final_summary.json` |
| Integrated decision | independent, gold-blind | 30 | acceptance risk 0/6, coverage 36.67% | `supplementary/s06d_…/s06d_final_summary.json` |
| External validity | TruthfulQA, domain shift | 50 | 0 accepted; 21/21 untruthful intercepted | `supplementary/s07d_…/s07d_final_summary.json` |

All safety-critical denominators fall below the registered assurance threshold of twenty. The dissertation reports transfer without observed decisive error, not demonstrated safety; Sections 5.10 and 6.3 set out the uncertainty in full.

---

## 5. Frozen operational configuration

| Stage | Model / method | Configuration |
|---|---|---|
| Decomposition | llama-3.1-8b-instant (Groq) | temperature 0; schema-validated JSON; SHA-256 call caching; five deterministic guardrail rules |
| Answer generation (external test only) | openai/gpt-oss-20b (Groq) | temperature 0; seed 20260831; 1,024 tokens |
| Sparse retrieval | BM25 over SQLite FTS5 | title weight 5.0; body weight 1.0; top 20; 5,416,536 pages |
| Dense retrieval | multi-qa-MiniLM-L6-cos-v1 + FAISS IVF-PQ | 384-d, L2-normalised; nlist 2048; PQ m=48, 8 bits; nprobe 128; seed 20260806; top 20 |
| Fusion | Reciprocal Rank Fusion | k = 60; evaluation depth 20; top five documents forwarded |
| Passage construction | two-sentence windows | stride 1; weights 0.65 / 0.20 / 0.15; earliest window on ties; 1,200-character cap |
| NLI | MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli, revision `6f5cf0a2b59cabb106aca4c287eed12e357e90eb` | max sequence 512; truncation disabled; premise = passage, hypothesis = claim; three targeted hypotheses |
| Sufficiency | semantic sufficiency predicate | entity coverage 1.00 and entity non-neutral ≥ 0.50; relation ≥ 0.60; qualifier ≥ 0.50; full-claim ≥ 0.70; partial at ≥ 0.40 |
| Conflict | cross-passage divergence flag | review-only signal; no threshold tuned |
| Calibration | global temperature scaling | T = 1.3905948912; argmax invariance enforced |
| Decision | conjunctive gate | τ = 0.90; no probability margin |

Frozen prompt versions are held inside the experiment artefacts rather than in a separate configuration folder: `phase_8a/E01/inputs/integrated_decomposition_prompt_v1.0.txt`, `phase_8b/frozen_module/…v1.1.txt`, and the operational `phase_10b/frozen_module/integrated_decomposition_prompt_v1.2.txt`.

---

## 6. Notebooks

Filenames encode execution order. Numeric prefixes are the main pipeline; `S` denotes supplementary studies; `C` the retrospective comparator.

**Specification and module construction (7)**
`01_dataset_validation` · `02_claim_decomposition_objective` · `03_claim_decomposition_schema` · `04_sentence_segmentation` · `05_factual_unit_classification` · `06_integrated_claim_decomposition_v1.0` · `07_validation_and_engineering_hardening`

**Claim decomposition (11)**
`08A_run_development_pilot_v1_1_formal_final` · `08B_pilot25_final_analysis_and_freeze` · `09A_prepare_validation100` · `09B_run_validation100_frozen_E02` · `10A_run_E03_targeted_development_regression` · `10B_review_E03_and_freeze` · `11A_prepare_validation500` · `11B_run_validation500_sample100_frozen_E03` · `11C_run_frozen_E03_guardrail_robustness_audit` · `12A_prepare_hotpotqa_stress_test` · `12B_run_hotpotqa_stress_test_frozen_E03`

**Retrieval (10)**
`13A_prepare_retrieval_input_contract` · `13B_validate_and_freeze_retrieval_inputs` · `13C_prepare_fever_evidence_corpus` · `14A_build_fever_bm25_baseline` · `14B_build_fever_dense_baseline` · `15A_evaluate_retrieval_query_strategies` · `15B_run_heldout_retrieval_evaluation` · `16A_prepare_hotpotqa_retrieval_stress_test` · `16B_run_hotpotqa_native_retrieval_stress_test` · `16C_consolidate_and_freeze_retrieval_module`

**Evidence, NLI, sufficiency, conflict (8)**
`17A_prepare_evidence_aggregation_inputs` · `17B_build_evidence_aggregation_layer` · `18A_prepare_nli_evaluation_inputs` · `18B_run_and_compare_pretrained_nli_candidates` · `18C_consolidate_and_freeze_nli_verifier` · `19A_prepare_evidence_sufficiency_and_conflict_inputs` · `19B_build_and_evaluate_evidence_sufficiency_layer` · `19C_evaluate_cross_passage_conflict_detection`

**Calibration and decision (5)**
`20A_audit_and_freeze_nli_calibration_population` · `20B_cross_validate_and_freeze_nli_calibration` · `21A_audit_and_freeze_claim_decision_population_and_contract` · `21B_build_and_freeze_conservative_claim_decision_layer` · `21C_evaluate_frozen_claim_decision_layer_retrospectively`

**Supplementary studies (18)**
`S01A`/`S01B` 70B decomposition sensitivity on HotpotQA · `S02A`/`S02B` 70B sensitivity on Validation500 · `S03A` semantic-mismatch provenance · `S04A` secondary NLI model comparison · `S05A`/`S05B`/`S05C` refined semantic sufficiency · `S06A` gate ablation · `S06B`/`S06C`/`S06D` independent FEVER end-to-end · `S07A`/`S07BC`/`S07D` TruthfulQA external validity · `S08` probability normalisation audit · `S09` frozen pipeline timing audit

**Retrospective comparator (3)**
`C01_define_and_freeze_fever_comparator_protocol` · `C02_build_and_freeze_fever_comparator_predictions` · `C03_evaluate_and_compare_fever_configurations`

**Figure regeneration (1)**
`figureschapter5` — regenerates Figures 5.1–5.4 from the frozen artefacts

**Demonstration**
`DEMO_CODE` — at `Code/` root rather than in `notebooks/`, as the entry point

**`archive/` (5)** — the E01-era pilot notebooks superseded by `08A_run_development_pilot_v1_1_formal_final`, and one duplicate copy of notebook 19B. Retained for development history.

---

## 7. Notes

**Credentials.** No API keys are stored anywhere in this bundle. The Groq key is read at runtime from Colab secrets via `userdata.get("GROQ_API_KEY")`. Running any notebook that calls the API requires supplying that secret.

**Large binaries excluded for size.** The BM25 index `fever_bm25_fts5_v1.sqlite` (5.92 GB) and the 22 dense FAISS shards (386 MB). Both are fully specified and hash-recorded in `phase_14a/results/phase14a_bm25_index_manifest.json` and `phase_14b/results/phase14b_dense_index_manifest.json`, including corpus fingerprint, tokenizer, weights, index parameters and training seed. The IVF-PQ training template is retained. Raw source datasets (FEVER, HotpotQA, the June 2017 Wikipedia dump) are also not included; their resolution and validation are recorded in `phase_13c`.

**Figures.** Figures 4.1–4.4 are architecture and decision-flow diagrams prepared for the report and are not generated from code. Figures 5.1–5.4 are regenerated from the frozen artefacts named in `PROJECT_MAP.md` §4 by `Code/notebooks/figureschapter5.ipynb`.

**`src/`** holds module scaffolding written by notebooks 03–07 during the specification stage. `src/config.py` contains Phase 3–7 development defaults only; frozen operational configuration is in the per-phase contracts, not in that file. From Phase 8 onward each phase carries its own frozen copy of the decomposition module.

**S02B.** The Llama 3.3 70B sensitivity run on Validation500 Sample100 completed and produced automatic comparison results showing a substantial in-domain regression relative to the frozen 8B configuration. Manual review of that run was not completed, and it is therefore not reported as a result in the dissertation. The automatic artefacts are retained in `experiments/supplementary_s02_validation500_model70b/`.

**Reproducibility limitation.** Phase-specific execution metadata were retained where logged, including decomposition-stage Groq 1.5.0, Pydantic 2.13.4 and spaCy 3.8.14. Exact Python version, hardware and complete later-stage library details were not consistently preserved across all stages; this is reported as a limitation in the dissertation.

**Inspection, not re-execution.** All results are stored as frozen artefacts. Re-running a phase notebook would issue new API calls and overwrite frozen outputs that the reported figures depend on. `DEMO_CODE.ipynb` is the notebook intended to be run.
