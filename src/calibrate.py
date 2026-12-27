import json, sys
sys.path.insert(0, "src")
import pagerag

pages = pagerag.load("pages.json")
idx = pagerag.PageIndex(pages)
facts = json.load(open("facts.json"))
fidx = pagerag.PageIndex([f["text"] for f in facts])
qs = json.load(open("questions.json"))

for q in qs:
    pg = idx.search(q["q"], 1)
    fh = fidx.search(q["q"], 1)
    # raw scores: recompute via the index internals
    def top_score(index, query):
        import math
        from collections import Counter
        toks = pagerag.tok(query)
        best = 0.0
        for i in range(index.N):
            s = 0.0
            dl = len(index.docs[i])
            for w in toks:
                f = index.tf[i].get(w, 0)
                if not f:
                    continue
                idf = math.log(1 + (index.N - index.df[w] + 0.5) / (index.df[w] + 0.5))
                s += idf * (f * 2.5) / (f + 1.5 * (0.25 + 0.75 * dl / index.avgdl))
            best = max(best, s)
        return round(best, 2)
    print(q["id"], q["type"][:4], "page", pg[0]["page"] if pg else None, top_score(idx, q["q"]),
          "| fact", fh[0]["page"] if fh else None, top_score(fidx, q["q"]))
