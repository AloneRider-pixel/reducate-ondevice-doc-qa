import sys, json, time
sys.path.insert(0, "src")
import pagerag, rag
from llama_cpp import Llama

LEGEND = ("If the context is a semester scheme table, its columns are: S.No, Course Code, "
          "Title of the Course, L, T, P/D, Duration of SEE in Hours, CIE, SEE, Credits. "
          "Read the header row before answering, and answer only the column that was asked for.")

pages = pagerag.load("pages.json")
idx = pagerag.PageIndex(pages)
qs = json.load(open("questions.json"))
llm = Llama(model_path="/tmp/models/qwen2.5-1.5b-instruct-q4_k_m.gguf",
            n_ctx=2048, n_threads=1, n_batch=128, verbose=False, seed=0)

for q in [qs[1], qs[2], qs[3]]:
    ps = pagerag.search_windowed(idx, q["q"], 2, 220)
    ps[0] = {"page": ps[0]["page"], "text": idx.pages[ps[0]["page"] - 1]}
    ctx = "\n\n".join("[Page {}] {}".format(p["page"], p["text"]) for p in ps)
    msgs = [{"role": "system", "content": rag.SYS + " " + LEGEND},
            {"role": "user", "content": "Context:\n" + ctx + "\n\nQuestion: " + q["q"]}]
    t = time.time()
    out = llm.create_chat_completion(messages=msgs, max_tokens=80, temperature=0.0)
    a = out["choices"][0]["message"]["content"].strip()
    print(q["id"], "| gold:", q["gold"], "|", round(time.time() - t, 1), "s |", a[:110].replace("\n", " "), flush=True)
