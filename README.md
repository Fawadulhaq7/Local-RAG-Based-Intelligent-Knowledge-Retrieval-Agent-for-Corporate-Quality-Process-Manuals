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

## Demo website

Double-click `start.bat` (or run `python site/build_site.py` then `python server.py`) and open http://127.0.0.1:8000.
Ask any question: the local models answer it live, token by token, with citations and the five passages they were given.
Answers are cached per model and question, so repeated questions return in about 0.2 s.
The page also replays recorded runs and shows the evaluation results.

Final report: `report/Report_Muhammad_Fawad_Ul_Haq.pdf`.
