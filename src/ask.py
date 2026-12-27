"""Ask one question from the command line.

    python3 src/ask.py "What are the maximum SEE marks for 22MTC01?"
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagerag, rag
from llama_cpp import Llama

MODEL = os.environ.get("MODEL", "./qwen2.5-1.5b-instruct-q4_k_m.gguf")
here = os.path.dirname(os.path.abspath(__file__))
pages = json.load(open(os.path.join(here, "..", "pages.json")))
index = pagerag.PageIndex(pages)
facts = json.load(open(os.path.join(here, "..", "facts.json")))
fidx = pagerag.PageIndex([f["text"] for f in facts])
fidx.fpage = [f["page"] for f in facts]

q = " ".join(sys.argv[1:]) or "How many credits does 22CSC01N carry?"
passages = pagerag.search_windowed(index, q, 1, 220)
passages[0]["text"] = pagerag.best_window(index.pages[passages[0]["page"] - 1], q, 260)
for h in fidx.search(q, 3):
    passages.append({"page": fidx.fpage[h["page"] - 1], "text": h["text"]})
ctx = "\n\n".join("[Page {}] {}".format(p["page"], p["text"]) for p in passages)

llm = Llama(model_path=MODEL, n_ctx=2048, n_threads=1, n_batch=128, verbose=False, seed=0)
out = llm.create_chat_completion(
    messages=[{"role": "system", "content": rag.SYS},
              {"role": "user", "content": "Context:\n" + ctx + "\n\nQuestion: " + q}],
    max_tokens=90, temperature=0.0, top_k=1, top_p=1.0, repeat_penalty=1.0)
print("\nQ:", q)
print("A:", out["choices"][0]["message"]["content"].strip())
print("Sources:", ", ".join("Page {}".format(p["page"]) for p in passages))
