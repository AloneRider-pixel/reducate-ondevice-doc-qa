"""Determinism check: the same question ten times with everything pinned."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagerag, rag
from llama_cpp import Llama

here = os.path.dirname(os.path.abspath(__file__))
pages = json.load(open(os.path.join(here, "..", "pages.json")))
facts = json.load(open(os.path.join(here, "..", "facts.json")))
idx = pagerag.PageIndex(pages)
fidx = pagerag.PageIndex([f["text"] for f in facts])
fidx.fpage = [f["page"] for f in facts]

Q = "What are the maximum SEE marks for the course 22MTC01?"
passages = pagerag.search_windowed(idx, Q, 1, 220)
passages[0] = {"page": passages[0]["page"],
               "text": pagerag.best_window(idx.pages[passages[0]["page"] - 1], Q, 260)}
for h in fidx.search(Q, 3):
    passages.append({"page": fidx.fpage[h["page"] - 1], "text": h["text"]})
ctx = "\n\n".join("[Page {}] {}".format(p["page"], p["text"]) for p in passages)
msgs = [{"role": "system", "content": rag.SYS},
        {"role": "user", "content": "Context:\n" + ctx + "\n\nQuestion: " + Q}]

llm = Llama(model_path="/tmp/models/qwen2.5-1.5b-instruct-q4_k_m.gguf",
            n_ctx=2048, n_threads=1, n_batch=128, verbose=False, seed=0)
outs = []
for i in range(10):
    o = llm.create_chat_completion(messages=msgs, max_tokens=90, temperature=0.0,
                                   top_k=1, top_p=1.0, repeat_penalty=1.0)
    outs.append(o["choices"][0]["message"]["content"].strip())
    print(i, repr(outs[-1][:80]), flush=True)
print("distinct:", len(set(outs)))
print("passages:", [p["page"] for p in passages])
