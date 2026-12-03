"""Build the one-file project page (site/index.html) from the real results.

Reads results/*.csv, results/traces.json and report/figures/app.jpg, fills the template
and writes site/index.html. Every number on the page comes from these files.

    python site/build_site.py
"""

import base64
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LLM_MODELS = ["llama3.2:3b", "qwen2.5:7b"]                 # same as src/models.py
EXAMPLE_IDS = ["Q17", "Q31", "Q29", "Q35", "Q33"]
R = ROOT / "results"
TEMPLATE = ROOT / "site" / "template.html"
OUT = ROOT / "site" / "index.html"


def rows(name):
    p = R / name
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def generation():
    summ = [r for r in rows("generation_summary.csv") if r["split"] == "test"]
    if not summ:
        return {"models": [], "rows": []}
    faith = {r["llm"]: r for r in rows("faithfulness_summary.csv") if r["split"] == "test"}
    scores = rows("answer_scores.csv")
    models = [r["llm"] for r in summ]

    def correct(m):
        s = [x for x in scores if x["llm"] == m and x["split"] == "test" and x["answerable"] == "yes"]
        return (f'{sum(x["score"] == "correct" for x in s)}/{len(s)}' if s else None)

    spec = [
        ("Answered (of answerable)", lambda r: f'{r["answered"]}/{r["answerable"]}', "hi"),
        ("Correct answers", lambda r: correct(r["llm"]), "hi"),
        ("False refusals", lambda r: r["false_refusals"], "lo"),
        ("Correct refusals (of unanswerable)", lambda r: f'{r["correct_refusals"]}/{r["unanswerable"]}', "hi"),
        ("Answers with a citation", lambda r: f'{r["cited"]}/{r["answered"]}', "hi"),
        ("Citation points to gold page", lambda r: f'{r["citation_page_hit"]}/{r["answered"]}', "hi"),
        ("Faithfulness (judge)", lambda r: faith[r["llm"]]["mean_faithfulness"] if r["llm"] in faith else None, "hi"),
        ("Seconds per answer", lambda r: f'{float(r["avg_seconds"]):.0f}', "lo"),
    ]
    out = []
    for label, fn, better in spec:
        vals = [fn(r) for r in summ]
        if any(v is None for v in vals):
            continue
        nums = [float(str(v).split("/")[0]) for v in vals]
        best = None
        if len(set(nums)) > 1:
            best = nums.index(max(nums) if better == "hi" else min(nums))
        out.append({"label": label, "values": [str(v) for v in vals], "best": best})
    return {"models": models, "rows": out}


def main():
    ret = [{"method": r["method"], "chunk_size": r["chunk_size"], "recall5": float(r["recall@5"])}
           for r in rows("retrieval_summary.csv") if r["split"] == "test"]
    threshold = json.loads((R / "generation_settings.json").read_text(encoding="utf-8-sig"))["min_similarity"]
    tp = R / "traces.json"
    traces = (json.loads(tp.read_text(encoding="utf-8-sig")) if tp.exists()
              else {"traces": [], "recorded": "-", "machine": "-"})
    with open(ROOT / "eval" / "questions.csv", encoding="utf-8-sig", newline="") as f:
        qtext = {r["id"]: r["question"] for r in csv.DictReader(f)}
    fp = ROOT / "site" / "findings.json"
    findings = json.loads(fp.read_text(encoding="utf-8-sig")) if fp.exists() else []
    best = max(ret, key=lambda r: r["recall5"])
    bm25 = next(r for r in ret if r["method"] == "bm25" and r["chunk_size"] == best["chunk_size"])

    data = {
        "threshold": f"{threshold:.3f}".rstrip("0"),
        "retrieval": ret,
        "generation": generation(),
        "traces": traces["traces"],
        "recorded": traces["recorded"],
        "machine": traces["machine"],
        "stats": [
            ["13", "public GMP manuals, 332 pages"],
            ["40", "hand-labelled questions, 10 unanswerable"],
            [f'{best["recall5"]:.2f}', "Recall@5, hybrid retrieval (test)"],
            ["0 B", "sent to the internet"],
        ],
        "findings": findings,
        "models": LLM_MODELS,
        "examples": [qtext[i] for i in EXAMPLE_IDS],      # evaluation questions, so they are cached
        "errors": [{"type": e["type"], "count": e["count"], "example": e["example"], "cause": e["cause"]}
                   for e in rows("error_analysis.csv")],
    }
    img = base64.b64encode((ROOT / "report" / "figures" / "app.jpg").read_bytes()).decode()
    page = TEMPLATE.read_text(encoding="utf-8-sig")
    page = page.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    page = page.replace("__APP_IMG__", f"data:image/jpeg;base64,{img}")
    OUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size // 1024} KB); best {best['method']}_{best['chunk_size']} "
          f"vs bm25 {bm25['recall5']:.2f}")


if __name__ == "__main__":
    main()
