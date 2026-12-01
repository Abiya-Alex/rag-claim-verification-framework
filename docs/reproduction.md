# Reproduction notes

This is a curated research archive, not a standalone runnable RAG service. The original notebooks are retained for implementation transparency; their outputs have been cleared. For a full rerun, restore the original private research artefacts and directory layout described in `original_readme.md` and `PROJECT_MAP.md`, download the datasets, and use a separate working copy.

The original Colab demo expects `/content/drive/MyDrive/MSc_Thesis_RAG_Verification` and frozen manifests containing absolute paths. It also needs the original operational population, frozen evidence/verification contracts and retrieval indexes. The complete dependency chain is not shipped here. Notebook 13C prepares the corpus; 14A builds BM25 and 14B builds dense FAISS. The original index manifests are included under `experiments/`. Original indexes were approximately 5.92 GB (BM25) and 386 MB (dense shards). Check corpus fingerprints and SHA-256 hashes against the original manifests.

Groq calls require a user-supplied `GROQ_API_KEY` in Colab secrets. Never commit credentials. The demo notebook lists its own package versions; the requirements file records the documented demo dependencies, not a complete verified environment lock. Later-stage environment details were not consistently preserved.

The archived aggregate results and configurations retain original bytes. Their references to omitted artefacts and absolute paths are intentional; the compact checkout cannot verify every original manifest. No new model runs were performed when packaging this portfolio.
