"""Page-level BM25 retrieval over the syllabus PDF.

Each PDF page is one document. A page in a syllabus is a self-contained unit
(one course, or one semester scheme table), so page-level retrieval keeps the
table rows and the course metadata together. Chunk-level retrieval is kept as
the ablation configuration.
"""
import json, math, re, os
from collections import Counter

STOP = set("""a an the of in on for to and or is are was were be been being with as by at from that this these those it its
what which who whom whose how many much does do did can could should would will shall may might must not no yes if then than
there their they them he she his her you your we our i me my""".split())


def tok(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1]


class PageIndex:
    def __init__(self, pages, max_words=700):
        self.pages = pages
        self.max_words = max_words
        self.docs = [tok(p) for p in pages]
        self.df = Counter()
        for d in self.docs:
            for w in set(d):
                self.df[w] += 1
        self.N = len(self.docs)
        self.avgdl = sum(len(d) for d in self.docs) / max(1, self.N)
        self.tf = [Counter(d) for d in self.docs]

    def search(self, query, k=3):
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
        out = []
        for _, i in scores[:k]:
            words = self.pages[i].split()
            out.append({"page": i + 1, "text": " ".join(words[: self.max_words])})
        return out


def load(pages_path):
    return json.load(open(pages_path))


def best_window(page_text, query, win=220):
    """Return the densest window of `win` words around query-term hits on a page."""
    words = page_text.split()
    if len(words) <= win:
        return page_text
    q = set(tok(query))
    scores = []
    step = max(20, win // 4)
    for i in range(0, max(1, len(words) - win), step):
        seg = [w.lower() for w in words[i:i + win]]
        scores.append((sum(1 for w in seg if w in q), i))
    if not scores:
        return " ".join(words[:win])
    scores.sort(reverse=True)
    start = max(0, scores[0][1] - 20)
    return " ".join(words[start:start + win])


def search_windowed(index, query, k=2, win=220):
    hits = index.search(query, k)
    return [{"page": h["page"], "text": best_window(index.pages[h["page"] - 1], query, win)} for h in hits]
