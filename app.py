"""Gradio web app: ask the GMP manuals a question and watch the answer being written live.

Everything runs on this laptop: hybrid retrieval (BM25 + bge), then a local LLM via Ollama.
The answer streams token by token, with a timeline of the pipeline (retrieve, gate, read,
write) and the five passages the model was given. "Both" runs llama3.2:3b and then
qwen2.5:7b on the same passages so they can be compared side by side.

Run from the project folder (Ollama must be running):
    python app.py
Then open http://127.0.0.1:7860
"""

import html
import re

import gradio as gr

from src.generate import Generator, load_settings, page_label
from src.models import LLM_MODELS
from src.retrieve_hybrid import HybridRetriever

SETTINGS = load_settings()
RETRIEVER = HybridRetriever(model=SETTINGS["retriever_model"], size=SETTINGS["chunk_size"])
CHUNK_TEXT = {c["chunk_id"]: c["text"] for c in RETRIEVER.bm25.chunks}     # id -> passage text
GENERATORS = {m: Generator(llm=m, retriever=RETRIEVER, settings=SETTINGS) for m in LLM_MODELS}

EXAMPLES = [
    "Can a lab keep retesting a sample until it gets a passing result?",
    "Who must review production records before a batch is released?",
    "A packaging operator keeps a water bottle next to the packing line. Is this allowed?",
    "Within how many days must a full OOS investigation be completed?",
    "What minimum password length does EU GMP Annex 11 require?",
]

CSS = """
:root { --violet: #8b7bff; --violet-soft: #8b7bff33; }
.gradio-container { max-width: 1180px !important; }
#hero { text-align: center; padding: 26px 10px 8px; position: relative; overflow: hidden; }
#hero::before { content: ""; position: absolute; left: 50%; top: -340px; width: 900px; height: 520px;
  transform: translateX(-50%); border-radius: 50%;
  background: radial-gradient(closest-side, transparent 78%, #c9c2ff 86%, #6c5cff88 90%, transparent 100%);
  filter: blur(6px); opacity: .9; pointer-events: none; }
#hero h1 { font-family: "Syne", "Segoe UI", sans-serif; letter-spacing: .14em; font-size: 34px; margin: 0; }
#hero p { opacity: .7; margin: 8px 0 0; }
.lane { border: 1px solid #ffffff1f; border-radius: 16px; padding: 16px 18px; background: #0d0d12; min-height: 120px; }
.lane h4 { margin: 0 0 10px; font: 600 12px/1 "JetBrains Mono", Consolas, monospace; letter-spacing: .12em; color: #a9a3ff; }
.tl { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 12px; }
.tl span { font: 500 11px/1 "JetBrains Mono", Consolas, monospace; padding: 6px 9px; border-radius: 999px;
  border: 1px solid #ffffff22; color: #8d8d93; }
.tl span.done { color: #e9e6ff; border-color: #8b7bff99; background: #8b7bff1f; }
.tl span.live { color: #fff; border-color: #fff; animation: pulse 1.1s ease-in-out infinite; }
@keyframes pulse { 50% { box-shadow: 0 0 0 4px var(--violet-soft); } }
.ans { font-size: 15px; line-height: 1.6; color: #ecebf2; white-space: pre-wrap; }
.ans .cite { font: 600 11px/1 "JetBrains Mono", monospace; padding: 2px 6px; border-radius: 5px; background: #8b7bff; color: #0b0b0e; }
.caret { display: inline-block; width: 8px; height: 1.05em; vertical-align: -2px; background: #c9c2ff; animation: blink 1s steps(1) infinite; }
@keyframes blink { 50% { opacity: 0; } }
.verdict { margin-top: 12px; font: 600 12px/1.4 "JetBrains Mono", monospace; }
.verdict.refused { color: #ffd38a; } .verdict.ok { color: #b9f2cf; }
.src { border-top: 1px solid #ffffff14; padding: 10px 0; }
.src b { font: 600 12px/1.4 "JetBrains Mono", monospace; }
.src .tag { font: 600 10px/1 "JetBrains Mono", monospace; padding: 3px 6px; border-radius: 4px; margin-left: 6px;
  border: 1px solid #ffffff33; color: #9a9aa0; }
.src .tag.cited { background: #8b7bff; color: #0b0b0e; border-color: #8b7bff; }
.src p { margin: 6px 0 0; font-size: 13px; opacity: .75; }
@media (prefers-reduced-motion: reduce) { .tl span.live, .caret { animation: none; } }
"""


def highlight(text: str) -> str:
    """Escape the answer and turn [S1] style tags into small violet badges."""
    safe = html.escape(text)
    return re.sub(r"\[(S\d+(?:\s*,\s*S\d+)*)\]", r'<span class="cite">\1</span>', safe)


def lane(llm: str, stage: str, text: str = "", sim: float | None = None, result: dict | None = None,
         t_first: float | None = None, t_now: float | None = None) -> str:
    """One model's panel: timeline chips, the streaming answer, and a verdict line when finished."""
    order = ["retrieve", "gate", "read", "write", "done"]
    labels = {
        "retrieve": "1 retrieve",
        "gate": f"2 gate {sim:.2f}" if sim is not None else "2 gate",
        "read": f"3 read sources {t_first:.0f}s" if t_first else "3 read sources",
        "write": "4 write",
        "done": "5 cite",
    }
    pos = order.index(stage)
    chips = "".join(
        f'<span class="{"done" if i < pos or stage == "done" else "live" if i == pos else ""}">{labels[s]}</span>'
        for i, s in enumerate(order))
    caret = '<span class="caret"></span>' if stage in ("read", "write") else ""
    body = highlight(text) + caret if text or caret else '<span style="opacity:.5">waiting</span>'
    verdict = ""
    if result:
        if result["refused"]:
            verdict = f'<div class="verdict refused">REFUSED by {result["refused_by"]} &middot; {result["seconds"]:.0f}s</div>'
        else:
            cites = ", ".join(f'{c["source"]} {html.escape(c["doc"])} {page_label(c["pages"])}' for c in result["citations"])
            speed = (f' &middot; {result["answer_tokens"] / result["writing_seconds"]:.1f} tokens/s'
                     if result.get("writing_seconds") else "")
            verdict = (f'<div class="verdict ok">ANSWERED &middot; {result["seconds"]:.0f}s{speed}<br>'
                       f'cited: {cites or "none"}</div>')
    elif t_now:
        verdict = f'<div class="verdict" style="opacity:.6">{t_now:.0f}s</div>'
    return f'<div class="lane"><h4>{llm.upper()}</h4><div class="tl">{chips}</div><div class="ans">{body}</div>{verdict}</div>'


def sources_html(retrieved: list[dict], cited: set[str]) -> str:
    out = []
    for s in retrieved:
        tag = '<span class="tag cited">CITED</span>' if s["source"] in cited else '<span class="tag">given</span>'
        text = CHUNK_TEXT.get(s["chunk_id"], "")
        out.append(f'<div class="src"><b>[{s["source"]}] {html.escape(s["doc"])}, {page_label(s["pages"])}</b>{tag}'
                   f'<p>{html.escape(text[:600])}{"..." if len(text) > 600 else ""}</p></div>')
    return "".join(out)


def ask(question: str, choice: str):
    question = (question or "").strip()
    models = LLM_MODELS if choice == "Both" else [choice]
    if not question:
        yield lane(LLM_MODELS[0], "retrieve", "Type a question first."), "", ""
        return

    panels = {m: (lane(m, "retrieve") if m in models else "") for m in LLM_MODELS}
    yield panels[LLM_MODELS[0]], panels[LLM_MODELS[1]], ""
    cited_all, retrieved = set(), []
    for m in models:
        text, sim, t_first = "", None, None
        for ev in GENERATORS[m].stream(question):
            if ev["event"] == "retrieved":
                sim, retrieved = ev["similarity"], ev["retrieved"]
                panels[m] = lane(m, "read", "", sim, t_now=ev["t"])
                yield panels[LLM_MODELS[0]], panels[LLM_MODELS[1]], sources_html(retrieved, cited_all)
            elif ev["event"] == "token":
                if t_first is None:
                    t_first = ev["t"]
                text += ev["text"]
                panels[m] = lane(m, "write", text, sim, t_first=t_first, t_now=ev["t"])
                yield panels[LLM_MODELS[0]], panels[LLM_MODELS[1]], gr.skip()
            else:
                r = ev["result"]
                cited_all |= {c["source"] for c in r["citations"]}
                panels[m] = lane(m, "done", r["answer"], sim, result=r, t_first=t_first)
                yield panels[LLM_MODELS[0]], panels[LLM_MODELS[1]], sources_html(retrieved, cited_all)


with gr.Blocks(title="GMP Manuals RAG") as demo:
    gr.HTML('<div id="hero"><h1>LOCAL RAG</h1><p>Answers only from 13 public GMP manuals, with file and page. '
            'Everything runs on this laptop.</p></div>')
    with gr.Row():
        question = gr.Textbox(label="Question", lines=2, scale=5,
                              placeholder="e.g. How long must batch records be kept?")
        choice = gr.Radio(["Both"] + LLM_MODELS, value="Both", label="Model", scale=2)
    button = gr.Button("Ask", variant="primary")
    gr.Examples(EXAMPLES, inputs=question)
    with gr.Row(equal_height=True):
        out_a = gr.HTML()
        out_b = gr.HTML()
    with gr.Accordion("The five passages the models were given", open=True):
        sources = gr.HTML()
    button.click(ask, inputs=[question, choice], outputs=[out_a, out_b, sources])
    question.submit(ask, inputs=[question, choice], outputs=[out_a, out_b, sources])

if __name__ == "__main__":
    demo.launch(theme=gr.themes.Monochrome(), css=CSS,
                head='<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Syne:wght@700'
                     '&family=JetBrains+Mono:wght@500;600&display=swap">')
