"""Rescore the stored run: fix a question key and apply the evidence gate.

H07's key was the bare string "4", which matched the "4" inside "(Page 47)" in a wrong
answer. The key is now the course code, so the answer has to name the course.
"""
import json, statistics, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
qs = {q["id"]: q for q in json.load(open(os.path.join(HERE, "..", "questions.json")))}
qs["H07"]["keys"] = ["22mtc01"]


def norm(s):
    return re.sub(r"[^a-z0-9. ]", " ", s.lower())


for name in ("main", "ablation_v1"):
    path = os.path.join(RES, name + ".jsonl")
    if not os.path.exists(path):
        continue
    rows = [json.loads(l) for l in open(path)]
    for r in rows:
        q = qs[r["id"]]
        got = norm(r["answer"])
        gated = r.get("abstained", False)
        r["answer_hit"] = all(k in got for k in q["keys"]) if q["keys"] else gated
        if q["type"] == "unanswerable":
            r["answer_hit"] = gated
    with open(path, "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")

    def s(t=None):
        sel = [r for r in rows if t is None or r["type"] == t]
        n = len(sel)
        hit = sum(1 for r in sel if r["answer_hit"])
        lat = [r["total_s"] for r in sel]
        return dict(n=n, correct=hit, acc=round(100.0 * hit / n, 1),
                    mean_s=round(statistics.mean(lat), 1), median_s=round(statistics.median(lat), 1))

    print(name, {t: s(t) for t in ("easy", "hard", "unanswerable", None)})
    print("  failures:", [r["id"] for r in rows if not r["answer_hit"]])
    print("  gated:", [(r["id"], r.get("gate_reason")) for r in rows if r.get("abstained")])
