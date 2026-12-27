import sys
sys.path.insert(0, "src")
import rag

ps = [{"page": 5, "text": "22MTC01 Linear Algebra CIE 40 marks SEE 60 marks Credits 4"},
      {"page": 10, "text": "22CSC01N credits 3"}]
for a in ["Page 125", "The maximum SEE marks are 60 (Page 5)",
          "The maximum SEE marks are 40 (Page 5)", "English", "NOT IN DOCUMENT",
          "The sum is 160 (Page 5)"]:
    print(repr(a), "->", rag.postcheck(a, ps))
