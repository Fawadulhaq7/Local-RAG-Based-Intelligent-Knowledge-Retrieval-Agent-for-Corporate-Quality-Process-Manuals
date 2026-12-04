# How this project works: a viva tutorial

Read this once, top to bottom. Each part says what it is, why it is there, and the number to remember.

## 1. The problem
Quality staff in pharma must follow long GMP manuals (FDA, EU, ICH, WHO). Finding the exact rule is slow. A chatbot like ChatGPT can answer, but it may invent rules and the documents leave the company. Goal: **answer only from the manuals, cite file and page, refuse when the manuals do not say, and run fully on a laptop.**

Research questions:
- **RQ1** Which retrieval finds the right page best?
- **RQ2** How much does the embedding model and chunk size matter?
- **RQ3** Which local LLM gives correct, cited answers and refuses safely?

## 2. The data
- 13 public PDFs, 332 pages.
- 72 questions written by hand, each with a gold file and page. 16 are **unanswerable** on purpose, several of them near misses (they sound answerable).
- Split: **dev** (10) for tuning, **test** (62) for the final numbers. Nothing was tuned on test.

## 3. The pipeline, step by step
**Built once (offline):**
1. **Extract** text from each PDF page (PyMuPDF), keeping the page number.
2. **Clean**: remove lines that repeat on many pages, like headers and footers (28% of lines).
3. **Chunk**: cut the text into pieces of about 450 tokens with 15% overlap, so a rule is not cut in half.
4. **Index** twice:
   - **BM25**, a keyword index: it scores chunks that share exact words with the question.
   - **Dense**: the **bge-small** model turns every chunk into a 384-number vector, and similar meanings get similar vectors. These are stored in ChromaDB.

**For every question:**
1. **Retrieve.** BM25 and bge each rank the chunks. **Reciprocal Rank Fusion** merges the two lists: score = sum of 1/(60 + rank). A chunk ranked well by both wins. The top 5 go forward.
2. **Gate.** If even the best chunk's similarity is below 0.595 (set on dev), refuse at once without calling the LLM.
3. **Prompt.** The 5 chunks are numbered [S1] to [S5], with file and page. The rules: use only these sources, end every sentence with a citation, copy numbers exactly, and reply "Not found in the provided manuals." if the answer is missing.
4. **Generate.** Ollama runs the LLM on the CPU with temperature 0, so the same question gives the same answer.
5. **Check citations.** The [S#] tags are read back and mapped to file and page. Tags pointing to a source that does not exist are flagged.

## 4. How it was evaluated
- **Recall@5**: is a gold page among the top 5 chunks? This measures retrieval.
- **MRR@10**: how high the first gold page is ranked (1/rank).
- **McNemar test**: checks whether two methods differ on the same questions by more than chance.
- **Answers**: the number of answerable questions answered, false refusals, correct refusals of unanswerable questions, citations present, citations pointing to a gold page, and correctness (correct, partial or wrong, scored by hand against the gold page).

## 5. The results to remember
| What | Number |
|---|---|
| Best retrieval: hybrid bge, 450 tokens | Recall@5 **0.80** (39/49) |
| BM25 alone | 0.67 |
| Hybrid vs BM25, McNemar | p = 0.031 (significant) |
| qwen2.5:7b | 34/49 correct, **13/13 unanswerable refused**, 42/42 answers cited |
| llama3.2:3b | 34/49 correct, 10/13 refused (**invented 2 answers**), 34/45 cited |
| Speed on CPU | llama about 33 s, qwen about 70 s per new question |

**Main message:** hybrid retrieval finds more right pages, and the bigger model is safer because it does not invent facts. Most errors start in retrieval.

## 6. Errors (know two examples)
- **Retrieval miss.** For Q12 the gold page ranked 7th, so llama answered "2 years" (wrong) and qwen refused.
- **Invented answer.** For Q35 llama said an OOS investigation must finish "within 3 working days"; the manuals give no such limit.
- **PDF artefact.** For Q17 both models said "maximum 8 retests": the 8 is a footnote number glued into the sentence during extraction.
- **False refusal.** For Q20 qwen refused although the answer was on a retrieved page; the strict refusal rule makes it over-careful.

## 7. The demo website
- `server.py` (FastAPI) runs the same pipeline and streams the answer word by word to the page, using Server-Sent Events.
- **Cache:** each (model, question) is answered once and saved, so it repeats in 0.2 s instead of 30 to 70 s.
- **Queue:** one model runs at a time and other questions wait their turn, because the CPU cannot run two models well.
- **Replay:** recorded runs play back at their real token timings.

## 8. Likely viva questions
- **Why RAG and not fine-tuning?** Rules change, and RAG only needs a re-index. It also gives page citations, and fine-tuning cannot show its source.
- **Why hybrid?** BM25 catches exact terms like "211.192" and dense retrieval catches paraphrases. Each fixes the other's misses.
- **Why RRF and not adding the scores?** BM25 and cosine scores are on different scales. RRF uses only the ranks, so it needs no tuning.
- **Why temperature 0?** The answers are repeatable, so the evaluation is fair.
- **Why did the gate not help?** Near-miss questions score as high as real ones (0.74 vs 0.60 to 0.80), so similarity cannot tell them apart. The prompt rule did the refusing.
- **Why is it slow?** The laptop has no usable GPU. The model must first read about 2,500 tokens of sources on the CPU. On a GPU it would take 1 to 3 s.
- **Limitations?** The test set (49 answerable questions) shows the retrieval gain but not a difference between the two LLMs. The correctness scoring is a single annotator's. Gold is page-level, not sentence-level.
- **Next steps?** A cross-encoder re-ranker for better retrieval, better PDF cleaning (footnotes), a larger test set, and a GPU.
- **Is any data sent out?** No. Ollama, the embeddings and the index all run locally. The demo works with the internet off.
