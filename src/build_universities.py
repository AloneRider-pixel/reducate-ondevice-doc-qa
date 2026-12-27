"""Build the university scoring sheet (Assignment 1, Part C).

Scores only what was verified from a public source in this pass. Features that a
campus evaluation would need - placement numbers, research output, fee levels,
accreditation grade - are deliberately NOT scored here unless the source showed
them, and the sheet says so, rather than inventing a number.

Scoring (max 10):
  Programme fit  0-5   5 dedicated B.Tech AI&DS; 4 AI&DS as a CSE specialisation; 3 AI-adjacent
  Academic home  0-3   3 dedicated AI department/school named; 1 sits inside CSE; 0 not shown
  Metro fit      0-2   2 Bengaluru / Hyderabad / Pune / Delhi NCR / Chennai; 1 other metro; 0 small city

verification: read = page opened and read in full this pass
              located = official programme or admissions page found, not read in full
              third-party = only an aggregator listing found
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "results")

ROWS = [
 # name, city, programme label, programme score, academic-home score, metro score, verification, source
 ("Amity University, Noida", "Noida (NCR)", "B.Tech Artificial Intelligence & Data Science, programme code 102043", 5, 1, 2, "read", "https://noida.amity.edu/ug/btech-artificial-intelligence-data-science"),
 ("Lovely Professional University", "Phagwara, Punjab", "B.Tech (CSE - Artificial Intelligence and Data Science), 8 semesters", 4, 1, 0, "read", "https://www.lpu.in/programmes/engineering/b-tech-cse-artificial-intelligence-and-data-science"),
 ("Galgotias University", "Greater Noida (NCR)", "Department of Artificial Intelligence and Data Science, B.Tech AI&DS", 5, 3, 2, "read", "https://www.galgotiasuniversity.edu.in/p/program/under-graduate/department-of-artificial-intelligence-and-data-science"),
 ("Shiv Nadar University", "Chennai", "B.Tech Artificial Intelligence and Data Science", 5, 1, 2, "read", "https://www.snuchennai.edu.in/ug-admissions/"),
 ("MIT World Peace University", "Pune", "B.Tech programme list, admission rule book 2026-27", 4, 0, 2, "read", "https://mitwpu.edu.in/uploads/events/press/FY_BTech-ADMISSION_RULE_BOOK_2026-27.pdf"),
 ("SRM Institute of Science and Technology", "Chennai", "B.Tech Artificial Intelligence / CSE Data Science", 4, 1, 2, "located", "https://www.srmist.edu.in/program/b-tech-artificial-intelligence"),
 ("Vellore Institute of Technology", "Vellore", "B.Tech programmes incl. AI&DS specialisations", 4, 1, 1, "located", "https://vit.ac.in/admissions/programmes-offered"),
 ("Manipal Institute of Technology (MAHE)", "Manipal", "B.Tech Computer Science with AI&DS specialisations", 4, 1, 0, "located", "https://www.manipal.edu/academics/programs/btech-computer-science-and-engineering.html"),
 ("NMIMS", "Indore", "B.Tech Artificial Intelligence & Data Science", 5, 1, 1, "located", "https://indore.nmims.edu/programs-stme/b-tech-ai-ds/"),
 ("Amrita Vishwa Vidyapeetham", "Coimbatore / Faridabad", "B.Tech AI and Data Science; School of Artificial Intelligence", 5, 3, 1, "located", "https://www.amrita.edu/program/btech-artificial-intelligence-and-data-science/"),
 ("SASTRA Deemed University", "Thanjavur", "Admissions page listing B.Tech AI&DS", 4, 0, 0, "located", "https://www.sastra.edu/admissions.html"),
 ("DY Patil University", "Pune", "B.Tech Artificial Intelligence and Data Science", 5, 1, 2, "located", "https://dypatiluniversitypune.edu.in/b-tech-in-artificial-intelligence-data-science.php"),
 ("Dr D Y Patil Institute of Technology (DPU SST)", "Pune", "B.Tech Artificial Intelligence and Data Science", 5, 1, 2, "located", "https://dypsst.dpu.edu.in/btech-in-artificial-intelligence-and-data-science-admission.aspx"),
 ("Ajeenkya DY Patil University", "Pune", "B.Tech Artificial Intelligence and Data Science", 5, 1, 2, "located", "https://soe.adypu.edu.in/b-tech-artificial-intelligence-and-data-science-b-tech"),
 ("JECRC University", "Jaipur", "B.Tech (CSE) Artificial Intelligence and Data Science", 4, 1, 1, "located", "https://jecrcuniversity.edu.in/admission/b-tech-cse-artificial-intelligence-and-data-science"),
 ("Sharda University", "Greater Noida (NCR)", "B.Tech (CSE) Artificial Intelligence & Data Science", 4, 1, 2, "located", "https://www.sharda.ac.in/programmes/btech-artificial-intelligence-data-science"),
 ("GD Goenka University", "Gurugram (NCR)", "B.Tech Artificial Intelligence and Data Science", 5, 1, 2, "located", "https://www.gdgoenkauniversity.com/course/btech-artificial-intelligence-and-data-science"),
 ("SGT University", "Gurugram (NCR)", "B.Tech CSE in Artificial Intelligence and Data Science", 4, 1, 2, "located", "https://sgtuniversity.ac.in/engineering/programmes/btech-cse-in-artificial-intelligence-and-data-science"),
 ("Amity University", "Hyderabad", "B.Tech AI&DS in Hyderabad prospectus 2026", 5, 1, 2, "located", "https://hyderabad.amity.edu/pdf/Prospectus_2026.pdf"),
 ("KIIT", "Bhubaneswar", "B.Tech programmes, information brochure 2026", 4, 0, 1, "located", "https://kiitee.kiit.ac.in/wp-content/uploads/2026/02/Information-Brochure-2026.pdf"),
 ("REVA University", "Bengaluru", "B.Tech AI&DS listed by aggregator", 4, 0, 2, "third-party", "https://www.shiksha.com/university/reva-university-bangalore-40416/courses/be-btech-bca"),
 ("Dr M G R Educational and Research Institute", "Chennai", "Admissions page, AI&DS not confirmed", 3, 0, 2, "located", "https://drmgrdu.ac.in/admissionss/"),
 ("Bennett University", "Greater Noida (NCR)", "Aggregator article on B.Tech AI&DS", 4, 0, 2, "third-party", "https://www.bennett.edu.in/media-center/blogs/"),
 ("Dhanalakshmi Srinivasan University", "Tiruchirappalli", "Admission and fee page, AI&DS not confirmed", 3, 0, 0, "located", "https://www.dsuniversity.edu.in/ad-fee-structure.php"),
 ("Christ University", "Bengaluru", "AICTE extension of approval report, programme not confirmed", 3, 0, 2, "third-party", "https://christuniversity.in/uploads/userfiles/file/BKC-EOA%20Report%202025-26.pdf"),
]

scored = []
for name, city, prog, p_fit, home, metro, ver, src in ROWS:
    total = p_fit + home + metro
    scored.append({"university": name, "city": city, "programme": prog,
                   "programme_fit_0_5": p_fit, "academic_home_0_3": home,
                   "metro_fit_0_2": metro, "total_0_10": total,
                   "verification": ver, "source": src})

scored.sort(key=lambda r: (-r["total_0_10"], r["university"]))

with open(os.path.join(OUT, "universities.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(scored[0].keys()))
    w.writeheader()
    w.writerows(scored)

top5 = scored[:5]
lines = ["# AI-enabled campus fit: 25 private universities in India", "",
         "Part C of the assignment. Public sources only, checked on 27 December 2026.", "",
         "## What is scored, and why", "",
         "An AI-enabled campus needs three things before it needs anything else: a programme that",
         "actually teaches AI and data science rather than a renamed CSE degree, an academic home",
         "with people whose job is AI, and a location where students can reach AI employers.", "",
         "| Feature | Marks | Why it is scored |", "|---|---|---|",
         "| Programme fit | 0-5 | 5 = a dedicated B.Tech AI & Data Science; 4 = AI&DS as a CSE specialisation; 3 = AI-adjacent only. A dedicated programme means dedicated faculty and labs. |",
         "| Academic home | 0-3 | 3 = a named department or school of AI; 1 = sits inside CSE; 0 = not shown on the public page. |",
         "| Metro fit | 0-2 | 2 = Bengaluru, Hyderabad, Pune, Delhi NCR or Chennai; 1 = another metro; 0 = small city. |", "",
         "**Deliberately not scored:** placement numbers, research output, fee levels and NAAC/NIRF",
         "grade. Those are the next things a real evaluation needs, but I did not verify them for all",
         "25 institutions in this pass, and a fabricated column would be worse than a missing one.", "",
         "## Verification level", "",
         "- `read` - the programme page was opened and read in full.",
         "- `located` - an official programme or admissions page was found but not read in full.",
         "- `third-party` - only an aggregator listing was found; treat the row as a lead, not a fact.", "",
         "## The sheet", "",
         "| # | University | City | Programme | Fit /5 | Home /3 | Metro /2 | Total /10 | Verified |",
         "|---|---|---|---|---|---|---|---|---|"]
for i, r in enumerate(scored, 1):
    lines.append("| {} | {} | {} | {} | {} | {} | {} | **{}** | {} |".format(
        i, r["university"], r["city"], r["programme"][:70], r["programme_fit_0_5"],
        r["academic_home_0_3"], r["metro_fit_0_2"], r["total_0_10"], r["verification"]))

lines += ["", "## Why the top five are at the top", ""]
reasons = {
 "Amity University, Noida": "A dedicated B.Tech AI & Data Science with its own programme code, inside the Delhi NCR market where the AI employers are, and the page names the AI and data modules rather than listing electives.",
 "Galgotias University": "The only one of the five with a named Department of Artificial Intelligence and Data Science on the programme page itself, which is the clearest evidence of a standing academic home rather than a specialisation inside CSE.",
 "Shiv Nadar University": "A dedicated B.Tech AI & Data Science in Chennai with an explicit mathematical foundation in probability and statistics - the right shape for a campus that wants to teach data science rather than prompt engineering.",
 "DY Patil University": "A dedicated AI&DS B.Tech in Pune, which has both the employer base and a cluster of institutions competing on AI programmes.",
 "Dr D Y Patil Institute of Technology (DPU SST)": "A dedicated AI&DS B.Tech in Pune, listed with its own admission path - same market advantage as DY Patil University and a separate campus to sell into.",
}
for r in top5:
    lines.append("- **{}** ({} /10) - {}".format(r["university"], r["total_0_10"], reasons.get(r["university"], "")))

lines += ["", "## What I would verify next, in this order", "",
          "1. Placement reports with numbers, because a vice chancellor asks that first.",
          "2. Faculty count in the AI department, because a dedicated programme with four faculty is a brochure, not a department.",
          "3. Whether the campus has its own GPU or lab budget, since on-device AI is the pitch.",
          "4. NAAC grade and NIRF band for the institution, which I left out here rather than guess.", ""]

open(os.path.join(OUT, "universities.md"), "w").write("\n".join(lines) + "\n")
print("rows:", len(scored), "| top:", scored[0]["university"], scored[0]["total_0_10"])
