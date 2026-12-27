#!/usr/bin/env bash
# One command: dependencies, model, document, index, first question.
# Safe to re-run - every step is skipped when its output already exists.
set -euo pipefail

cd "$(dirname "$0")"

MODEL_SIZE="${MODEL_SIZE:-1.5b}"
MODEL="qwen2.5-${MODEL_SIZE}-instruct-q4_k_m.gguf"
PDF="BE-AIDS_R22A-I-VIII-Sem-Syllabus-21.08.2025.pdf"
PDF_URL="https://www.cbit.ac.in/wp-content/uploads/2025/08/BE-AIDS_R22A-I-VIII-Sem-Syllabus-21.08.2025.pdf"
QUESTION="${1:-How many credits does the course 22CSC01N carry?}"

say() { printf '\n== %s\n' "$1"; }

say "python"
python3 -c 'import sys; assert sys.version_info >= (3, 9), "python 3.9+ required"; print(sys.version.split()[0], "ok")'

say "dependencies"
python3 - <<'PY'
import importlib, subprocess, sys
need = []
for mod, pkg in (("llama_cpp", "llama-cpp-python"), ("pdfplumber", "pdfplumber")):
    try:
        importlib.import_module(mod)
    except ImportError:
        need.append(pkg)
if need:
    cmd = [sys.executable, "-m", "pip", "install", "--quiet",
           "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cpu"] + need
    print("installing:", " ".join(need))
    subprocess.check_call(cmd)
print("dependencies ok")
PY

say "model ($MODEL)"
if [ ! -f "$MODEL" ]; then
  curl -L --fail --progress-bar -o "$MODEL" \
    "https://huggingface.co/Qwen/Qwen2.5-${MODEL_SIZE^}-Instruct-GGUF/resolve/main/$MODEL"
fi
ls -lh "$MODEL" | awk '{print "model present:", $9, $5}'

say "document"
if [ ! -f "$PDF" ]; then
  curl -L --fail --progress-bar -o "$PDF" "$PDF_URL"
fi
if [ ! -f pages.json ]; then
  python3 - "$PDF" <<'PY'
import json, subprocess, sys
pdf = sys.argv[1]
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
pages = txt.split("\f")
json.dump(pages, open("pages.json", "w"))
print("pages.json:", len(pages), "pages")
PY
else
  echo "pages.json present"
fi

say "table fact lines"
if [ ! -f facts.json ]; then
  python3 src/build_facts.py
else
  echo "facts.json present"
fi

say "ask"
MODEL="./$MODEL" python3 src/ask.py "$QUESTION"
