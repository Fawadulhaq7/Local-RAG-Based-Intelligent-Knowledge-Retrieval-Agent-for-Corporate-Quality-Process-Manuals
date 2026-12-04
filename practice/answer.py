# Step 8: let a local LLM answer from the retrieved chunks, with citations, and refuse if unsure.
import re
import sys

import ollama

from hybrid import hybrid_search

REFUSAL = "Not found in the provided manuals."
GATE = 0.595            # below this best similarity, refuse without asking the LLM
SYSTEM = f"""You are an assistant for pharmaceutical GMP quality questions.
Answer ONLY from the numbered sources the user gives you.
Rules:
1. Use only facts stated in the sources. Never add outside knowledge.
2. End every sentence with the source it came from, like [S1] or [S2][S4].
3. Copy numbers, time limits and section numbers exactly as the source writes them.
4. Keep the answer short: at most 4 sentences.
5. If the sources do not contain the answer, reply with exactly this and nothing else:
{REFUSAL}"""


def ask(question, model="llama3.2:3b"):
    chunks, sim = hybrid_search(question, 5)
    if sim < GATE:
        print(REFUSAL, "(gate)")
        return
    sources = "\n\n".join(f"[S{i}] {c['doc']}, page {c['pages'][0]}\n{c['text']}"
                          for i, c in enumerate(chunks, start=1))
    stream = ollama.chat(model=model, stream=True, options={"temperature": 0, "num_ctx": 8192},
                         messages=[{"role": "system", "content": SYSTEM},
                                   {"role": "user", "content": f"Sources:\n\n{sources}\n\nQuestion: {question}\nAnswer:"}])
    answer = ""
    for part in stream:                                   # print each piece as it arrives
        piece = part["message"]["content"]
        answer += piece
        print(piece, end="", flush=True)
    print()
    for n in sorted({int(n) for n in re.findall(r"S\s*(\d+)", answer)}):
        if 1 <= n <= len(chunks):
            print(f"  [S{n}] {chunks[n - 1]['doc']} pages {chunks[n - 1]['pages']}")


if __name__ == "__main__":
    ask(" ".join(sys.argv[1:]) or "Can a lab keep retesting a sample until it gets a passing result?")
