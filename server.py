"""Project website with live answering: the page plus a small API that runs the real pipeline.

Open http://127.0.0.1:8000, type a question, and the local models answer it on this laptop.
The answer streams into the page token by token (Server-Sent Events).

Speed:
  * Cache: an answer is computed once per (model, question) and saved in results/answer_cache.jsonl.
    Asking it again streams the saved answer back in about a second. The 80 evaluation answers
    (40 questions x 2 models) are loaded into the cache at start.
  * Warm models: both models are loaded into memory at start and kept loaded (keep_alive),
    so the first question does not wait for a model to load.
  * Default model is llama3.2:3b (about 2x faster than qwen2.5:7b on this CPU).
Scale:
  * Questions are queued: one runs on the CPU at a time, others wait their turn and see their
    place in the queue. Set OLLAMA_HOST to point at a faster machine (GPU server) with no code change.

Run (easiest): double-click start.bat. Or from the project folder:
    python site/build_site.py
    python server.py

Endpoints:
    GET /                    the project page (site/index.html)
    GET /api/health          {"ok": true, "models": [...], "cached": n, "queue": n}
    GET /api/ask?q=...&llm=llama3.2:3b|qwen2.5:7b|both
                             a stream of events: queued, retrieved, token, done (per model), then end
"""

import json
import os
import re
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

from src.generate import Generator, load_settings
from src.models import LLM_MODELS

from src.retrieve_hybrid import HybridRetriever

ROOT = Path(__file__).parent
PAGE = ROOT / "site" / "index.html"
CACHE_FILE = ROOT / "results" / "answer_cache.jsonl"
PORT = 8000

SETTINGS = load_settings()
RETRIEVER = HybridRetriever(model=SETTINGS["retriever_model"], size=SETTINGS["chunk_size"])
CHUNK_TEXT = {c["chunk_id"]: c["text"] for c in RETRIEVER.bm25.chunks}
GENERATORS = {m: Generator(llm=m, retriever=RETRIEVER, settings=SETTINGS) for m in LLM_MODELS}

CPU = threading.Lock()           # one model run at a time; the CPU cannot run two well
QUEUE = {"waiting": 0}
CACHE: dict[tuple[str, str], dict] = {}

app = FastAPI(title="GMP RAG")
# let the page call the API even when opened as a file or from another address
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])


def norm(q: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", q.lower()).strip()


def load_cache() -> None:
    """Fill the cache from earlier answers: the evaluation runs, then anything asked on the page."""
    files = [ROOT / "results" / f"answers_{m.replace(':', '-')}.jsonl" for m in LLM_MODELS] + [CACHE_FILE]
    for f in files:
        if f.exists():
            for line in f.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                CACHE[(r["llm"], norm(r["question"]))] = r


def save(result: dict) -> None:
    CACHE[(result["llm"], norm(result["question"]))] = result
    with open(CACHE_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")


def with_text(retrieved: list[dict]) -> list[dict]:
    return [{**s, "text": CHUNK_TEXT.get(s["chunk_id"], "")[:700]} for s in retrieved]


def sse(obj: dict) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


def replay(r: dict):
    """Stream a cached answer back quickly, word by word, so it still reads like writing."""
    start = time.time()
    yield {"event": "retrieved", "retrieved": with_text(r["retrieved"]), "similarity": r["similarity"],
           "t": 0.0, "cached": True}
    for piece in re.findall(r"\S+\s*", r["answer"]):
        time.sleep(0.012)
        yield {"event": "token", "text": piece, "t": round(time.time() - start, 3)}
    yield {"event": "done", "result": r, "cached": True}


def live(m: str, q: str):
    for ev in GENERATORS[m].stream(q):
        if ev["event"] == "retrieved":
            ev = {**ev, "retrieved": with_text(ev["retrieved"])}
        elif ev["event"] == "done":
            save(ev["result"])
        yield ev


@app.get("/")
def page():
    return FileResponse(PAGE)


@app.get("/api/health")
def health():
    return {"ok": True, "models": LLM_MODELS, "default": LLM_MODELS[0],
            "cached": len(CACHE), "queue": QUEUE["waiting"] + CPU.locked()}


@app.get("/api/ask")
def ask(q: str = Query(..., min_length=3, max_length=500), llm: str = LLM_MODELS[0]):
    models = LLM_MODELS if llm == "both" else [llm]
    if any(m not in LLM_MODELS for m in models):
        return JSONResponse({"error": f"unknown model {llm}"}, status_code=400)
    q = q.strip()

    def events():
        try:
            yield sse({"event": "start", "models": models})
            for m in models:
                hit = CACHE.get((m, norm(q)))
                if hit:
                    for ev in replay(hit):
                        yield sse({**ev, "llm": m})
                    continue
                ahead = QUEUE["waiting"] + CPU.locked()
                QUEUE["waiting"] += 1
                if ahead:
                    yield sse({"event": "queued", "llm": m, "ahead": ahead})
                with CPU:
                    QUEUE["waiting"] -= 1
                    for ev in live(m, q):
                        yield sse({**ev, "llm": m})
            yield sse({"event": "end"})
        except Exception as e:                      # e.g. Ollama not running
            yield sse({"event": "error", "message": str(e)})

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def warm_up() -> None:
    """Load both models into memory now, so the first visitor does not wait for loading."""
    import ollama
    for m in LLM_MODELS:
        try:
            with CPU:
                ollama.chat(model=m, messages=[{"role": "user", "content": "hi"}],
                            options={"num_ctx": 8192, "num_predict": 1}, keep_alive="60m")
            print(f"  {m} loaded", flush=True)
        except Exception as e:
            print(f"  could not load {m}: {e}  (is Ollama running?)", flush=True)


if __name__ == "__main__":
    load_cache()
    print(f"Cached answers: {len(CACHE)}")
    threading.Thread(target=warm_up, daemon=True).start()
    if not os.environ.get("NO_BROWSER"):
        threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    print(f"Open http://127.0.0.1:{PORT}  (Ctrl+C to stop)")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
