"""Local, on-device retrieval-augmented QA over a public PDF.

No cloud model, no paid API: BM25 retrieval (pure Python) + a quantised
Qwen2.5-0.5B-Instruct GGUF run through llama-cpp-python on CPU.
"""
import json, math, re, time, os, resource
from collections import Counter

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "qwen2.5-0.5b-instruct-q4_k_m.gguf")
PAGES_PATH = os.path.join(os.path.dirname(__file__), "..", "pages.json")

STOP = set("""a an the of in on for to and or is are was were be been being with as by at from that this these those it its
what which who whom whose how many much does do did can could should would will shall may might must not no yes if then than
there their they them he she his her you your we our i me my""".split())

def tok(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1]

class Index:
    def __init__(self, pages, chunk_words=110, overlap=25):
        self.chunks = []
        for pno, text in enumerate(pages, start=1):
            words = text.split()
            if not words:
                continue
            step = max(1, chunk_words - overlap)
            for i in range(0, len(words), step):
                piece = words[i:i + chunk_words]
                if len(piece) < 20:
                    continue
                self.chunks.append({"page": pno, "text": " ".join(piece)})
        self.docs = [tok(c["text"]) for c in self.chunks]
        self.df = Counter()
        for d in self.docs:
            for w in set(d):
                self.df[w] += 1
        self.N = len(self.docs)
        self.avgdl = sum(len(d) for d in self.docs) / max(1, self.N)
        self.tf = [Counter(d) for d in self.docs]

    def search(self, query, k=4):
        q = tok(query)
        scores = []
        for i in range(self.N):
            s = 0.0
            dl = len(self.docs[i])
            for w in q:
                f = self.tf[i].get(w, 0)
                if not f:
                    continue
                idf = math.log(1 + (self.N - self.df[w] + 0.5) / (self.df[w] + 0.5))
                s += idf * (f * 2.5) / (f + 1.5 * (0.25 + 0.75 * dl / self.avgdl))
            if s > 0:
                scores.append((s, i))
        scores.sort(reverse=True)
        return [self.chunks[i] for _, i in scores[:k]]

SYS = ("You answer questions using ONLY the numbered context passages. "
       "Each passage is labelled with its page number. "
       "CIE and SEE are different columns: when asked for SEE marks give the SEE number, "
       "when asked for CIE give the CIE number. "
       "Answer in one or two short sentences and end with the page you used in the form (Page N). "
       "If the context does not contain the answer, reply exactly: NOT IN DOCUMENT")

def build_prompt(passages, question):
    ctx = "\n\n".join(f"[Page {p['page']}] {p['text']}" for p in passages)
    return (f"Context:\n{ctx}\n\nQuestion: {question}\n"
            f"Answer using only the context above. End with (Page N). "
            f"If the answer is not there, reply exactly: NOT IN DOCUMENT")

class QA:
    def __init__(self, chunk_words=110, overlap=25, top_k=4, n_ctx=3072):
        self.pages = json.load(open(PAGES_PATH))
        self.index = Index(self.pages, chunk_words, overlap)
        self.top_k = top_k
        from llama_cpp import Llama
        t0 = time.time()
        self.llm = Llama(model_path=MODEL_PATH, n_ctx=n_ctx, n_threads=1,
                         n_batch=256, verbose=False, seed=0)
        self.load_s = time.time() - t0

    def ask(self, question):
        t0 = time.time()
        passages = self.index.search(question, self.top_k)
        t1 = time.time()
        out = self.llm(build_prompt(passages, question),
                       max_tokens=160, temperature=0.0, top_p=1.0,
                       stop=["\n\nQuestion:", "\nQuestion:"])
        t2 = time.time()
        text = out["choices"][0]["text"].strip()
        usage = out["usage"]
        return {
            "question": question,
            "answer": text,
            "retrieved_pages": [p["page"] for p in passages],
            "retrieval_s": round(t1 - t0, 3),
            "generate_s": round(t2 - t1, 3),
            "total_s": round(t2 - t0, 3),
            "completion_tokens": usage.get("completion_tokens"),
        }

def postcheck(answer, passages):
    """Evidence gate. Returns (abstain: bool, reason: str).

    A small model will sometimes answer a question the document does not answer, or
    cite a page it was not given. Both break the promise that an answer can be
    checked, so an answer is only accepted when a passage that was actually
    retrieved supports it.
    """
    a = answer.strip()
    low = a.lower()
    if "not in document" in low:
        return True, "model abstained"
    cited = [int(x) for x in re.findall(r"page\s*(\d+)", low)]
    body = re.sub(r"\(?\s*page\s*\d+\s*\)?", " ", low)
    toks = [w for w in re.findall(r"[a-z0-9]+", body)
            if (w.isdigit() or (w not in STOP and len(w) > 2))]
    if not toks:
        return True, "answer carried no content beyond a citation"
    if cited and passages:
        allowed = {p["page"] for p in passages}
        if not set(cited) & allowed:
            return True, "cited a page that was not retrieved"
    blob = " ".join(p["text"].lower() for p in passages)
    nums = [w for w in re.findall(r"\d+(?:\.\d+)?", body) if len(w) < 7]
    missing = [n for n in nums if n not in blob]
    if missing:
        return True, "answer contained a number absent from every retrieved passage: " + ", ".join(missing[:3])
    return False, "supported"


def peak_rss_mb():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)
