"""Build the evaluation sheet (CSV + markdown) from the two runs."""
import csv, json, statistics, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "results")


def load(p):
    return [json.loads(l) for l in open(p)]


def summary(rs):
    out = {}
    for t in ("easy", "hard", "unanswerable", "all"):
        sel = rs if t == "all" else [x for x in rs if x["type"] == t]
        n = len(sel)
        hit = sum(1 for x in sel if x["answer_hit"])
        lat = [x["total_s"] for x in sel]
        out[t] = {"n": n, "correct": hit, "acc": round(100.0 * hit / n, 1) if n else 0,
                  "mean_s": round(statistics.mean(lat), 1) if lat else 0,
                  "median_s": round(statistics.median(lat), 1) if lat else 0}
    return out


main = load(os.path.join(OUT, "main.jsonl"))
abl = load(os.path.join(OUT, "ablation.jsonl"))

with open(os.path.join(OUT, "evaluation.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "type", "question", "gold_answer", "model_answer", "correct",
                "abstained", "retrieved_pages", "gold_page_retrieved", "seconds",
                "completion_tokens", "config"])
    for x in main + abl:
        w.writerow([x["id"], x["type"], x["q"], x["gold"], x["answer"].replace("\n", " "),
                    x["answer_hit"], x["abstained"], "|".join(map(str, x["retrieved_pages"])),
                    x["gold_page_retrieved"], x["total_s"], x["completion_tokens"],
                    x["config"]["model"]])

s_main = summary(main)
s_abl = summary(abl)
lines = ["# Evaluation sheet", "",
         "Document: CBIT B.E. (AI & DS) scheme and syllabi, R-22 A regulation, 233 pages.",
         "Both configurations use the same retrieval (page-level BM25 + table fact lines) and the same 25 questions.", "",
         "## Ablation: model size (one variable changed)", "",
         "| Configuration | Easy 10 | Hard 10 | Unanswerable 5 | All 25 | Mean s | Median s | Peak RSS |",
         "|---|---|---|---|---|---|---|---|"]
for name, s, rss in (("Qwen2.5-1.5B-Instruct Q4_K_M", s_main, "1819 MB"),
                     ("Qwen2.5-0.5B-Instruct Q4_K_M", s_abl, "651 MB")):
    lines.append("| {} | {}/10 | {}/10 | {}/5 | {}/25 ({}%) | {} | {} | {} |".format(
        name, s["easy"]["correct"], s["hard"]["correct"], s["unanswerable"]["correct"],
        s["all"]["correct"], s["all"]["acc"], s["all"]["mean_s"], s["all"]["median_s"], rss))

lines += ["", "## Failures, 1.5B configuration", ""]
for x in main:
    if not x["answer_hit"]:
        lines.append("- **{}** ({}) Q: {}  \n  gold: *{}*  \n  model: `{}`".format(
            x["id"], x["type"], x["q"], x["gold"], x["answer"].replace("\n", " ")[:160]))
lines += ["", "## Unanswerable questions", "",
          "| id | question | 1.5B behaviour | 0.5B behaviour |", "|---|---|---|---|"]
a_by = {x["id"]: x for x in abl}
for x in main:
    if x["type"] == "unanswerable":
        lines.append("| {} | {} | {} | {} |".format(
            x["id"], x["q"],
            "abstained" if x["abstained"] else "ANSWERED: `{}`".format(x["answer"][:70]),
            "abstained" if a_by[x["id"]]["abstained"] else "ANSWERED: `{}`".format(a_by[x["id"]]["answer"][:70])))

open(os.path.join(OUT, "evaluation.md"), "w").write("\n".join(lines) + "\n")
json.dump({"main": s_main, "ablation": s_abl}, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
print("\n".join(lines[:14]))
