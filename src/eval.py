"""Evaluation harness: 25 questions, two retrieval configurations, honest numbers.

Config A (main): page-level BM25, top page in full, second page as a 220-word window.
Config B (ablation): chunk-level BM25 (110-word chunks), top 4 chunks.

Usage:
  python3 eval.py --mode page --model /tmp/models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
      --out results/main.jsonl --limit 5
  python3 eval.py --mode chunk --model /tmp/models/qwen2.5-0.5b-instruct-q4_k_m.gguf \
      --out results/ablation.jsonl
Resumes: question ids already present in --out are skipped.
"""
import argparse, json, os, re, sys, time, resource

sys.path.insert(0, os.path.dirname(__file__))
import rag, pagerag
from llama_cpp import Llama

NOT = "not in document"


def norm(s):
    return re.sub(r"[^a-z0-9. ]", " ", s.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--mode", choices=["page", "chunk"], default="page")
    ap.add_argument("--chunk", type=int, default=110)
    ap.add_argument("--overlap", type=int, default=25)
    ap.add_argument("--topk", type=int, default=2)
    ap.add_argument("--nctx", type=int, default=2048)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    qs = json.load(open(os.path.join(here, "..", "questions.json")))
    done = set()
    if os.path.exists(args.out):
        for line in open(args.out):
            try:
                done.add(json.loads(line)["id"])
            except Exception:
                pass
    todo = [q for q in qs if q["id"] not in done]
    if args.limit:
        todo = todo[:args.limit]
    if not todo:
        print("all done")
        return

    pages = json.load(open(os.path.join(here, "..", "pages.json")))
    t0 = time.time()
    facts = json.load(open(os.path.join(here, "..", "facts.json")))
    if args.mode == "page":
        index = pagerag.PageIndex(pages)
        fidx = pagerag.PageIndex([f["text"] for f in facts])
        fidx.fpage = [f["page"] for f in facts]
    else:
        index = rag.Index(pages, args.chunk, args.overlap)
    llm = Llama(model_path=args.model, n_ctx=args.nctx, n_threads=1, n_batch=128,
                verbose=False, seed=0)
    load_s = round(time.time() - t0, 1)
    n = getattr(index, "N", None) or len(index.chunks)
    print("mode={} docs={} load_s={}".format(args.mode, n, load_s), flush=True)

    with open(args.out, "a") as fh:
        for q in todo:
            tr = time.time()
            if args.mode == "page":
                passages = pagerag.search_windowed(index, q["q"], 1, 220)
                for h in fidx.search(q["q"], 3):
                    passages.append({"page": fidx.fpage[h["page"] - 1], "text": h["text"]})
                passages[0] = {"page": passages[0]["page"],
                               "text": pagerag.best_window(index.pages[passages[0]["page"] - 1], q["q"], 260)}
            else:
                passages = index.search(q["q"], args.topk)
            t1 = time.time()
            ctx = "\n\n".join("[Page {}] {}".format(p["page"], p["text"]) for p in passages)
            msgs = [{"role": "system", "content": rag.SYS},
                    {"role": "user", "content": "Context:\n" + ctx + "\n\nQuestion: " + q["q"]}]
            out = llm.create_chat_completion(messages=msgs, max_tokens=90, temperature=0.0, top_k=1, top_p=1.0, repeat_penalty=1.0)
            t2 = time.time()
            ans = out["choices"][0]["message"]["content"].strip()
            gated, why = rag.postcheck(ans, passages)
            got = norm(ans)
            cited = [int(m) for m in re.findall(r"page\s*(\d+)", ans.lower())]
            rec = {
                "id": q["id"], "type": q["type"], "q": q["q"], "gold": q["gold"],
                "answer": ans,
                "retrieved_pages": [p["page"] for p in passages],
                "gold_page_retrieved": (q["page"] in [p["page"] for p in passages]) if q["page"] else None,
                "answer_hit": (all(k in got for k in q["keys"]) if q["keys"] else gated),
                "abstained": gated,
                "gate_reason": why,
                "model_abstained": NOT in got,
                "cited_pages": cited,
                "citation_correct": (q["page"] in cited) if (q["page"] and cited) else None,
                "retrieval_s": round(t1 - tr, 3),
                "generate_s": round(t2 - t1, 3),
                "total_s": round(t2 - tr, 3),
                "completion_tokens": out["usage"].get("completion_tokens"),
                "config": {"model": os.path.basename(args.model), "mode": args.mode,
                           "topk": args.topk, "chunk": args.chunk if args.mode == "chunk" else None,
                           "n_ctx": args.nctx},
            }
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            print("{} hit={} abst={} t={}s :: {}".format(
                rec["id"], rec["answer_hit"], rec["abstained"], rec["total_s"], ans[:80].replace("\n", " ")),
                flush=True)
    print("peak_rss_mb", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1), flush=True)


if __name__ == "__main__":
    main()
