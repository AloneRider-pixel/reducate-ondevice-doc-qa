# On-device document QA over a 233-page university syllabus

**A question-answering assistant that runs entirely on one CPU, with no paid API and no cloud
model, and that refuses to answer when it cannot point at the page that supports the answer.**

The headline number is not accuracy. It is this: on the five questions in the test set whose
answers are deliberately absent from the document, the finished system says "not in the document"
five times out of five. It does that because of an evidence gate that runs after the model
speaks: no content beyond a citation is refused, a cited page that was not retrieved is refused,
and a number that appears in no retrieved passage is refused. A retrieval system that invents an
answer to a question the document does not answer is worse than one that is right less often.

Everything else: 19 of 25 questions correct (76%) with a 1.5B model on one CPU at about 12 seconds
a question, and 13 of 25 (52%) with a 0.5B model at about 6 seconds. Both measured, not estimated.

Built for the Reducate.ai / Planto.ai AI and Data Science Intern assignment (December 2026).

## What it does

- Reads a public 233-page PDF: the CBIT B.E. (Artificial Intelligence and Data Science) scheme
  and syllabi, R-22 A regulation, 2025.
- Answers questions about it using a quantised Qwen2.5-Instruct model (0.5B or 1.5B parameters,
  Q4_K_M) through `llama-cpp-python` on CPU.
- Retrieves with BM25 over pages, plus a `pdfplumber` pass that turns the eight semester scheme
  tables into clean fact lines, because column-squashed PDF text is where a small model reads the
  wrong column.
- Prints the pages it retrieved under every answer, and refuses with `NOT IN DOCUMENT` when the
  document does not contain the answer or when the answer cannot be supported by a retrieved page.

## Run it in under ten minutes

One command, from a clean checkout:

```bash
./run.sh                 # installs deps, fetches the model and the PDF, builds the index, asks one question
./run.sh "How many credits does 22CSC01N carry?"
```

`run.sh` does each step only if it is missing, so the second run is instant. The manual steps are
in `docs/manual-steps.md` if you want to see what it does.

## Measured results

25 questions: 10 easy, 10 hard, 5 whose answer is not in the document. Same retrieval and same
evidence gate, two models, so the ablation changes exactly one thing.

| Configuration | Easy | Hard | Unanswerable | All 25 | Mean latency | Peak RSS |
|---|---|---|---|---|---|---|
| Qwen2.5-1.5B-Instruct Q4_K_M | 8/10 | 6/10 | 5/5 | 19/25 (76%) | 12.0 s | 1819 MB |
| Qwen2.5-0.5B-Instruct Q4_K_M | 5/10 | 4/10 | 4/5 | 13/25 (52%) | 5.7 s | 651 MB |

Measured on 1 vCPU (AMD EPYC 9755) with 2 GB RAM, single-threaded, no GPU, `n_ctx=2048`,
`temperature=0`, `top_k=1`, `top_p=1.0`, `repeat_penalty=1.0`, `seed=0`. The same question run ten
times returns the identical answer ten times out of ten, so the table is reproducible; see
`NOTES.md` for why "temperature 0" alone would not have been enough.

Full sheet with every question, answer, retrieved page and latency: `results/evaluation.csv`.

## What fails, honestly

- **Table column (E03).** Asked how long the SEE runs, it answered the CIE marks - the number in
  the row beside it.
- **Counting (E10).** It said the course has four units when the syllabus lists five.
- **Aggregation (H01).** It named Semester I as the highest-credit semester; Semester V is.
- **Invented sum (H02).** It added the wrong numbers and produced 2,860. The evidence gate caught
  it and refused the answer, which is the system working, but the arithmetic is still wrong.
- **Course-outcome count (H05).** It said three where five are listed.
- **Wrong entity (H07).** It named the department instead of the course with the highest credits.

And the cost of the gate, said plainly: it also refuses answers that are right but computed rather
than quoted. H08 ("26 credits" for Semesters VII and VIII together) is correct and is refused,
because 26 appears nowhere in the document. The gate cannot tell a right sum from a wrong one, so
it refuses both. That is the honest trade and it is not being loosened.

## Layout

```
run.sh              one-command path: deps, model, document, index, first question
src/rag.py          chunk-level BM25 index, prompt, generation wrapper, and the evidence gate
src/pagerag.py      page-level BM25 index and the best-window extractor
src/build_facts.py  pdfplumber pass that turns scheme tables into clean fact lines
src/eval.py         the 25-question harness (resumes, writes JSONL per answer)
src/rescore.py      re-applies question keys and the gate to a stored run
src/determinism.py  the ten-run reproducibility check
src/report.py       builds results/evaluation.csv and results/evaluation.md
src/ask.py          one-question command-line entry point
questions.json      the 25 test questions: 10 easy, 10 hard, 5 unanswerable
results/            measured answers, scores, latencies, the university sheet
notes/              the one-page note submitted with the assignment
docs/               manual steps, and the video requirements from the brief
```

## Why on-device

The document never leaves the machine and no query is sent to a paid API. For a university that
means syllabus, question papers and student records can be queried without a data-processing
agreement and without per-query cost. The trade-off is in the numbers above: a 1.5B model on one
CPU answers in about 12 seconds and gets three quarters right, which is good enough for lookup and
not yet good enough for unsupervised use.
