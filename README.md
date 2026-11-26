# GMP RAG: Local Question Answering over Quality Manuals

A fully local Retrieval-Augmented Generation assistant that answers questions from public quality and GMP manuals (FDA, WHO, EU GMP), cites the document and page, and refuses when the evidence is weak.

Course project, Natural Language Processing, NED University.

## Status

Work in progress.

## Setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Layout

- `data/raw/` source PDFs (not committed, see `data/SOURCES.md`)
- `data/processed/` extracted chunks (not committed)
- `src/` ingestion, chunking, retrieval, generation
- `eval/` question set and metrics
- `results/` experiment results and charts
