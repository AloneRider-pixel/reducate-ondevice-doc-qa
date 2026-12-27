# NOTES: three things worth writing down

## 1. "temperature 0" does not buy determinism in llama.cpp

The first evaluation run was not reproducible. Re-asking the same question through the
single-question entry point gave a different answer from the scored run - 40 instead of 60 on a
table-column question - at `temperature=0`.

The cause was not the model and not the retrieval. It was the sampler. llama.cpp's default
`top_k` is 40, and with `top_k=40` the sampler still walks a candidate set even when temperature
is zero; the path it takes can vary between runs. Pinning the sampler closes it:

```python
llm.create_chat_completion(messages=msgs, max_tokens=90, temperature=0.0,
                           top_k=1, top_p=1.0, repeat_penalty=1.0)
```

With `top_k=1`, `top_p=1.0`, `repeat_penalty=1.0`, `seed=0` and one thread, ten consecutive runs
of the same question returned the identical answer ten times out of ten (`src/determinism.py`).
Retrieval was also made deterministic: BM25 ties are broken by page order rather than by whatever
order the dict happened to iterate in.

The general trap: any evaluation that reports "temperature 0" as its reproducibility claim is
claiming something it has not established. Pin the sampler, run the same question ten times, and
publish the count of distinct answers.

## 2. An evidence gate is worth more than accuracy on a small model

A 0.5B or 1.5B model will answer a question the document does not answer. That is not a rare
edge case; it happened on one of five unanswerable questions before the gate existed.

The gate runs after generation and refuses an answer when:

- it contains no content beyond a page citation ("Page 125"),
- it cites a page that was not among the retrieved passages,
- it contains a number that appears in no retrieved passage.

Effect: unanswerable questions went from 4/5 to 5/5, and an invented sum was caught. Cost: a
correct but *computed* answer is also refused, because the number is nowhere in the document
(H08, "26 credits" for two semesters added together). The gate cannot distinguish a right sum from
a wrong one, so it refuses both. That is the honest failure mode for a system whose promise is
that every answer can be checked.

The week-two version is a derivation allowance: accept a computed answer when every input number
appears in a retrieved passage and the operation is shown. That was deliberately not attempted
here, because it needs its own test set to avoid quietly reopening the hole.

## 3. Tables, not model size, were the biggest source of wrong answers

`pdftotext -layout` keeps a table's shape visually but loses it semantically: the header row sits
above a block of numbers, and a small model asked for the SEE marks happily returns the CIE marks
from the cell next door.

Two changes fixed most of it:

1. Retrieval moved from 110-word chunks to whole pages, because a syllabus page is a
   self-contained unit (one course, or one semester scheme table).
2. A `pdfplumber` pass rewrites each scheme-table row as a sentence: *"Semester I course 22MTC01
   Linear Algebra & Calculus: Duration of SEE 3 hours, CIE maximum marks 40, SEE maximum marks 60,
   Credits 4."*

After that, the same model that answered "40" answered "60". The remaining table failure (E03)
is intermittent rather than fixed, which is why the sheet reports it rather than claiming it.

## 4. If GitHub's web uploader fails at the commit step, stop retrying in that session

The repository was created through GitHub's web UI. The first commit of two files succeeded;
every later attempt in that session failed at the commit step with an error page, including a
single 7.2 MB zip, a single 4 KB pair of text files, and a three-file batch. All of them staged
fine - the upload page listed every file - so the failure was in the web commit, not in the files.
The cause was not established.

The same web uploader, driven from a different browser session, committed the whole tree without
a single failure: one commit per folder (root, src, results, notes, docs), each staged and
committed in one pass.

What to do if you hit the same wall:

1. Do not retry inside the same session. Five attempts discovered the same failure.
2. Commit from a fresh session, or from a lane that has git access to the account. Either avoids
   whatever state the failing session was in.

Do not conclude the files are bad or the account is broken. Check the commit history: if the
earlier commit exists, the account and the credentials are fine.
