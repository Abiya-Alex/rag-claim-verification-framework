# Claim-level evidence verification for RAG

This project grew out of my MSc AI dissertation (September 2026). I wanted to investigate why a retrieved passage is not always enough to justify a generated statement, and whether a separate claim-level verification layer could make that distinction explicit.

The framework breaks a response into atomic claims, retrieves evidence and makes a conservative decision for each claim. It uses pretrained models rather than task-specific fine-tuning. The output is an evidence-linked trust map, not a single hallucination score.

## Architecture

![Verification pipeline](assets/pipeline.png)

The retrieval layer combines SQLite FTS5 BM25 and FAISS dense retrieval using reciprocal rank fusion (k=60). The top five documents supply evidence passages for targeted DeBERTa NLI. Evidence sufficiency, cross-passage divergence and calibrated NLI confidence are then evaluated by a deterministic decision gate.

![Decision gate](assets/decision_gate.png)

[Evidence sufficiency](assets/sufficiency.png) · [Example trust map](assets/trust_map.png)

## Results

| Experiment | Evaluation population | Result |
|---|---|---|
| Atomic decomposition | 100 held-out FEVER examples | 86% manual acceptance |
| Hybrid retrieval | 85 held-out claims | 80% Complete Evidence Set@20 |
| NLI | Gold evidence / retrieved evidence / MNLI | 88.46% / 72.00% / 90.33% accuracy |
| Refined sufficiency | 14 clean reserve examples | 78.57% accuracy |
| Calibration | 128 rows, 81 claim groups | ECE 0.0699 → 0.0403 |
| Independent end-to-end | 30 FEVER claims | 6 accepted, 5 rejected, 19 abstained; no incorrect decisive outcomes |

These are original dissertation results, not new runs. The independent test resolves only 11 of 30 claims; the small decisive denominators do not establish safety.

![NLI confusion matrices](assets/nli_confusion.png)

![Risk and coverage](assets/risk_coverage.png)

[Decision distribution](assets/decision_distribution.png) · [Gate ablation](assets/gate_ablation.png)

The retrospective comparator found 15 incorrect acceptances for unverified pass-through and none for either whole-claim NLI or the proposed pipeline. It does not isolate a benefit from claim granularity. HotpotQA decomposition acceptance was only 12% on 25 stress cases; the TruthfulQA external test had zero coverage. The fixed 2017 Wikipedia corpus and conservative sufficiency gate limit transfer.

## Inspect the results locally

Python 3 is sufficient for this read-only summary of the archived independent evaluation:

```bash
python inspect_results.py
```

## Implementation and reproduction

- `DEMO_CODE.ipynb`: original Colab demonstration, with cell outputs cleared.
- `notebooks/`: original numbered research notebooks, including index-building and evaluation stages; superseded archive notebooks omitted.
- `src/`: early decomposition modules and development scaffolding. Later pipeline logic is in the notebooks, not a standalone application.
- `experiments/`: selected original aggregate results and frozen configurations, retaining their relative paths.
- `assets/`: figures extracted from the dissertation.
- `data/`: upstream dataset references.
- `reports/`: [public dissertation copy](reports/research_report.pdf).

The original notebooks expect a Google Drive project root and complete frozen artefacts. This compact portfolio does **not** contain the full experiment dependency chain, datasets, sealed labels or indexes. The original live demo and full phase runs cannot run from this checkout alone. Do not rerun notebooks against the original frozen research directory: some phases write outputs. See [reproduction notes](docs/reproduction.md) and the [original project map](docs/PROJECT_MAP.md).

## Research protocol

The study used staged SHA-256 manifests, review gates, prior-use exclusion and a freeze–seal–predict–unseal protocol. The full dissertation describes the protocol, results and limitations. Manual adjudication was conducted by one researcher.

Author: Abiya Alex.
