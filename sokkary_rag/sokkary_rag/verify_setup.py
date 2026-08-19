"""Fast, network-free environment verification for the hackathon setup."""

from importlib.util import find_spec
from pathlib import Path
import sys

REQUIRED = ("chromadb", "groq", "numpy", "pdfplumber", "requests", "sentence_transformers", "torch")


def main() -> int:
    missing = [name for name in REQUIRED if find_spec(name) is None]
    data_dir = Path("data/raw")
    pdf_count = len(list(data_dir.glob("*.pdf"))) if data_dir.exists() else 0
    if missing:
        print("Missing packages: " + ", ".join(missing))
        return 1
    if not pdf_count:
        print("No PDFs found in data/raw.")
        return 1
    print(f"Python {sys.version.split()[0]} OK")
    print(f"Dependencies OK; found {pdf_count} source PDF(s).")
    print("Next: ensure Ollama is running, then run python build_index.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
