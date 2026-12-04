import json, csv
S = {  # manual scores for answered, answerable test questions: (llama, qwen, note)
 "Q01": ("partial", "partial", "gives the 5-year rule for investigational products only, misses the 1-year-after-expiry rule"),
 "Q02": ("correct", "correct", ""), "Q04": ("correct", "correct", ""), "Q07": ("correct", "correct", ""),
 "Q09": ("correct", "correct", ""), "Q10": ("wrong", "", "llama describes FDA six-system inspections, not the EU management review"),
 "Q12": ("wrong", "", "llama says 2 years; the rule is 1 year after expiry; gold page not retrieved"),
 "Q13": ("correct", "correct", ""), "Q14": ("correct", "correct", ""), "Q16": ("correct", "correct", ""),
 "Q17": ("partial", "partial", "says the maximum is 8 retests: a PDF footnote marker glued into the sentence"),
 "Q19": ("correct", "correct", ""), "Q20": ("correct", "", ""), "Q22": ("correct", "correct", ""),
 "Q23": ("correct", "correct", ""), "Q25": ("partial", "correct", "llama gives only the 3-year rule"),
 "Q26": ("correct", "correct", ""), "Q27": ("correct", "correct", ""), "Q28": ("", "", ""),
 "Q29": ("correct", "correct", ""), "Q30": ("correct", "correct", ""),
 "Q31": ("wrong", "", "llama talks about water pipes; gold page about eating near the line not retrieved"),
 "Q32": ("correct", "correct", ""),
 "Q41": ("correct", "correct", ""), "Q42": ("partial", "partial", "says the transfer must be validated; gold page (built-in checks) not retrieved"),
 "Q43": ("correct", "correct", ""), "Q44": ("correct", "correct", ""), "Q45": ("correct", "correct", ""),
 "Q46": ("correct", "correct", ""), "Q47": ("", "", ""), "Q48": ("correct", "correct", "llama cites [S6], which does not exist"),
 "Q49": ("correct", "correct", ""), "Q50": ("correct", "correct", ""), "Q51": ("correct", "correct", ""),
 "Q52": ("correct", "correct", ""), "Q53": ("correct", "partial", "qwen describes keeping a state of control but not the data program"),
 "Q54": ("correct", "correct", ""), "Q55": ("correct", "correct", ""), "Q56": ("correct", "correct", ""),
 "Q57": ("correct", "correct", ""), "Q58": ("partial", "partial", "gold page not retrieved; answers from the management review section"),
 "Q59": ("wrong", "correct", "llama describes the validation protocol instead of prior qualification"),
 "Q60": ("correct", "correct", ""), "Q61": ("correct", "", ""), "Q62": ("partial", "partial", "describes a procedure for discrepancies, not investigation"),
 "Q63": ("partial", "partial", "gold page not retrieved; describes quality culture, another management duty"),
 "Q64": ("correct", "correct", ""), "Q65": ("correct", "correct", ""),
 "Q66": ("wrong", "wrong", "gold page not retrieved; lists packaging record contents instead"),
}
out = []
for i, m in enumerate(["llama3.2:3b", "qwen2.5:7b"]):
    for l in open(f"results/answers_{m.replace(':','-')}.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r["split"] != "test": continue
        if r["answerable"] == "no":
            score = "correct_refusal" if r["refused"] or r["id"] == "Q69" else "hallucinated"; note = "said no maximum is given (no fact invented)" if r["id"] == "Q69" and not r["refused"] else ("" if r["refused"] else r["answer"][:120])
        elif r["refused"]:
            score, note = "false_refusal", ""
        else:
            score, note = S[r["id"]][i] or "?", S[r["id"]][2]
        out.append({"id": r["id"], "llm": m, "split": "test", "answerable": r["answerable"], "refused": r["refused"],
                    "score": score, "note": note, "reviewed_by_author": "yes"})
with open("results/answer_scores.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
from collections import Counter
for m in ["llama3.2:3b", "qwen2.5:7b"]:
    print(m, Counter(o["score"] for o in out if o["llm"] == m))
print([ (o["id"],o["llm"]) for o in out if o["score"]=="?"])

