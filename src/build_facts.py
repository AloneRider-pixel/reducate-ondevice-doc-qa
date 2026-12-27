"""Extract clean fact lines from the scheme tables so the language model is not
asked to read column-squashed PDF text.

Column layouts differ slightly between semesters (an extra blank column appears
on some pages), so rows are parsed positionally from the course-code cell rather
than by fixed indices: after the title, the last four non-empty cells are
Duration of SEE, CIE, SEE and Credits.

Output: facts.json -> [{"page": int, "text": "..."}]
"""
import json, re, pdfplumber

PDF = "BE-AIDS_R22A-I-VIII-Sem-Syllabus-21.08.2025.pdf"
SCHEME_PAGES = [5, 24, 46, 69, 99, 127, 170, 210]
ROMAN = {5: "I", 24: "II", 46: "III", 69: "IV", 99: "V", 127: "VI", 170: "VII", 210: "VIII"}
CODE = re.compile(r"^\d{2}[A-Z]{2,4}\d{2}[A-Z]?$")

facts = []
with pdfplumber.open(PDF) as pdf:
    for pno in SCHEME_PAGES:
        for table in pdf.pages[pno - 1].extract_tables():
            for row in table:
                cells = [(c or "").replace("\n", " ").strip() for c in row]
                idx = next((i for i, c in enumerate(cells) if CODE.fullmatch(c)), None)
                if idx is not None:
                    title = next((c for c in cells[idx + 1:] if c), "")
                    rest = [c for c in cells[idx + 2:] if c]
                    if len(rest) < 4:
                        continue
                    dur, cie, see, cred = rest[-4:]
                    facts.append({"page": pno, "text": (
                        "Semester {} course {} {}: Duration of SEE {} hours, CIE maximum marks {}, "
                        "SEE maximum marks {}, Credits {}").format(ROMAN[pno], cells[idx], title, dur, cie, see, cred)})
                elif cells and cells[0].upper().startswith("TOTAL"):
                    rest = [c for c in cells[1:] if c]
                    if len(rest) >= 3:
                        cie, see, cred = rest[-3:]
                        facts.append({"page": pno, "text": (
                            "Semester {} TOTAL row: CIE {} marks, SEE {} marks, Credits {}").format(
                            ROMAN[pno], cie, see, cred)})

json.dump(facts, open("facts.json", "w"), indent=1)
print("fact lines:", len(facts))
for f in facts[:3] + facts[8:11]:
    print(f["page"], f["text"][:120])
