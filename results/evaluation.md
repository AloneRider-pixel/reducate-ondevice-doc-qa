# Evaluation sheet

Document: CBIT B.E. (AI & DS) scheme and syllabi, R-22 A regulation, 233 pages.
Both configurations use the same retrieval (page-level BM25 + table fact lines) and the same 25 questions.

## Ablation: model size (one variable changed)

| Configuration | Easy 10 | Hard 10 | Unanswerable 5 | All 25 | Mean s | Median s | Peak RSS |
|---|---|---|---|---|---|---|---|
| Qwen2.5-1.5B-Instruct Q4_K_M | 8/10 | 6/10 | 5/5 | 19/25 (76.0%) | 12.0 | 12.9 | 1819 MB |
| Qwen2.5-0.5B-Instruct Q4_K_M | 5/10 | 4/10 | 4/5 | 13/25 (52.0%) | 5.7 | 5.9 | 651 MB |

## Failures, 1.5B configuration

- **E03** (easy) Q: How many hours is the semester end examination (SEE) for the theory courses in Semester I?  
  gold: *3 hours*  
  model: `40`
- **E10** (easy) Q: How many units does the course 22CSC01N syllabus have?  
  gold: *Five units (UNIT I to UNIT V)*  
  model: `The course 22CSC01N syllabus has 4 units.`
- **H01** (hard) Q: Which semester carries the highest total credits, and how many credits is it?  
  gold: *Semester V, 24 credits*  
  model: `Semester I carries the highest total credits, with 20 credits.`
- **H02** (hard) Q: What is the sum of the total credits of all eight semesters?  
  gold: *160 credits*  
  model: `440 + 460 + 24 + 410 + 490 + 210 + 230 + 220 = 2,860`
- **H05** (hard) Q: How many course outcomes are listed for 22CSC01N?  
  gold: *Five course outcomes*  
  model: `3`
- **H07** (hard) Q: Which course in Semester I carries the highest number of credits, and how many?  
  gold: *22MTC01 Linear Algebra & Calculus, 4 credits*  
  model: `Artificial Intelligence and Data Science (Page 47)`

## Unanswerable questions

| id | question | 1.5B behaviour | 0.5B behaviour |
|---|---|---|---|
| U01 | Who is the Director of the institute? | abstained | ANSWERED: `Director, HoD/Senior faculty, mentor and faculty expert from the same ` |
| U02 | What is the hostel fee per semester? | abstained | abstained |
| U03 | What is the highest placement package offered to AI and Data Science students in 2025? | abstained | abstained |
| U04 | How many students are enrolled in the B.E. Artificial Intelligence and Data Science programme? | abstained | abstained |
| U05 | Which company sponsors the department's AI lab? | abstained | abstained |
