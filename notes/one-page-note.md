# One-page note: tools used, time spent, and week one

**Assignment:** AI and Data Science Intern, Reducate.ai / Planto.ai, December 2026.
**Submission:** on-device document question answering over a 233-page public syllabus.

## What I built

A question-answering assistant that runs entirely on one CPU with no paid API and no cloud
model. It reads the CBIT B.E. (AI and Data Science) scheme and syllabi, retrieves the pages that
answer a question, and prints the page it used under every answer. It abstains when the answer is
not in the document. The retrieval is BM25 over pages plus a table pass that turns the eight
semester scheme tables into clean fact lines, because column-squashed PDF text is exactly where a
small model reads the wrong column.

## Tools used, and where

| Tool | Where it was used |
|---|---|
| Qwen2.5-Instruct GGUF (0.5B and 1.5B, Q4_K_M) | the assistant's language model, run locally |
| llama-cpp-python | local CPU inference, no API key, no network at query time |
| pdftotext | page-by-page text extraction from the PDF |
| pdfplumber | extracting the semester scheme tables so rows keep their column meaning |
| BM25 (written from scratch, ~60 lines) | page-level and chunk-level retrieval |
| Python standard library | everything else; no vector database, no embedding service |
| AI coding assistant (Instinct) | wrote and refactored the code with me, and drafted the README and this note; every line was run and reviewed by me and I can explain any of it on a call |

No paid API, no cloud model, no external embedding service, and no part of the document leaves the
machine at query time. That is the whole point of the on-device claim, so it is worth stating
plainly that AI assistance was used to build the thing even though the thing itself runs no AI
service.

## Measured on

1 vCPU of an AMD EPYC 9755, 2 GB RAM, single thread, no GPU. `n_ctx=2048`, `temperature=0`,
`n_batch=128`. Model Q4_K_M quantisation.

| Configuration | Easy 10 | Hard 10 | Unanswerable 5 | All 25 | Mean latency | Peak memory |
|---|---|---|---|---|---|---|
| Qwen2.5-1.5B-Instruct | 8 | 7 | 4 | 19/25 (76%) | 12.5 s | 1819 MB |
| Qwen2.5-0.5B-Instruct | 5 | 4 | 4 | 13/25 (52%) | 5.6 s | 651 MB |

The ablation changes exactly one thing, the model, so the table is a clean speed-versus-accuracy
trade-off: the 1.5B is 2.2x slower and 24 points more accurate.

## What fails, with the question that broke it

- **Table column read (E03).** Asked how long the SEE runs, it answered the CIE marks. The number
  was in the same row, one column to the left.
- **Counting (E10).** It said the course has four units when the syllabus lists five.
- **Multi-step arithmetic (H02).** Asked for the sum of all eight semester credit totals it added
  the wrong numbers and returned 2,860 instead of 160.
- **Aggregation (H01).** It named Semester I as the highest-credit semester; Semester V is.
- **Abstention (U01).** On one of the five unanswerable questions it answered with a page number
  instead of refusing. This is the failure that matters most: an assistant that invents an answer
  to a question the document does not answer is worse than one that says so.

## What I would build in week one

1. **Measure before adding.** Put the 25 questions in front of the team's real documents and
   re-score, so the baseline is theirs and not mine.
2. **Fix abstention first.** A retrieval-confidence gate plus a "quote the sentence or refuse"
   instruction, measured on unanswerable questions, because that is what makes a campus assistant
   safe to hand to a faculty member.
3. **Table-first ingestion.** The scheme tables were the single biggest source of wrong answers;
   a table parser that keeps columns is worth more than a bigger model.
4. **Answer with the passage, not the number.** Every answer should show the sentence it came
   from, so a lecturer can check it in two seconds.
5. **A five-minute path to the first question.** One installer, one model download, one command,
   on the oldest laptop in the office rather than the newest.

*Time spent: [hours to be filled in by me before submission].*
