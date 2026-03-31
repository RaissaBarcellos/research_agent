#pip install paperscraper arxiv requests tqdm pypdf

import os
import json
import re
import time
import requests
from tqdm import tqdm
from pypdf import PdfReader
import arxiv

from paperscraper.scholar import get_and_dump_scholar_papers
from paperscraper.pdf import save_pdf

PDF_DIR = "pdfs"
KB_DIR = "knowledge_base"
JSON_FILE = "papers.json"

os.makedirs(PDF_DIR, exist_ok=True)
os.makedirs(KB_DIR, exist_ok=True)

METHODS_FILE = os.path.join(KB_DIR, "methods.md")

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "phi3"

QUERIES = [
    "survey methodology",
    "qualitative research methods",
    "experimental design",
    "case study methodology",
    "design science research methodology"
]

# novo client arxiv
ARXIV_CLIENT = arxiv.Client()


def call_llm(prompt):
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0}
            }
        )
        return response.json().get("response", "")
    except:
        return ""


def safe_json_parse(text):
    try:
        return json.loads(text)
    except:
        match = re.search(r"\[.*\]", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                return []
    return []



def extract_text(path):
    try:
        reader = PdfReader(path)
        text = ""
        for p in reader.pages:
            text += (p.extract_text() or "") + "\n"
        return text
    except:
        return ""



def download_pdf_robust(paper, filename):
    # 1. DOI
    doi = paper.get("doi")
    if doi:
        try:
            save_pdf({'doi': doi}, filepath=filename)
            if os.path.exists(filename):
                return True
        except:
            pass

    # 2. pdf_url
    pdf_url = paper.get("pdf_url")
    if pdf_url:
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            r = requests.get(pdf_url, headers=headers, timeout=15)

            if r.status_code == 200 and "pdf" in r.headers.get("Content-Type", ""):
                with open(filename, "wb") as f:
                    f.write(r.content)
                return True
        except:
            pass

    return False



def download_from_arxiv(query):
    paths = []

    search = arxiv.Search(
        query=query,
        max_results=5,
        sort_by=arxiv.SortCriterion.Relevance
    )

    results = ARXIV_CLIENT.results(search)

    for result in results:
        try:
            title = result.title.replace("/", "_").replace("\\", "_")
            filename = os.path.join(PDF_DIR, f"{title[:80]}.pdf")

            if not os.path.exists(filename):
                result.download_pdf(filename=filename)

            paths.append(filename)

        except Exception as e:
            print("Erro arXiv:", e)

    return paths



def extract_methods(text):
    prompt = f"""
Extract ALL research methods.

Only include GENERAL scientific research methods.

DO NOT include:
- domain-specific techniques (e.g., astronomy, biology)
- specific experiments or datasets
- named surveys or instruments
- statistical models unless widely used as methodology

Only include methods that are reusable across studies.

Return JSON list:

[
  {{
    "method_name": "",
    "description": "",
    "when_to_use": "",
    "limitations": [],
    "category": ""
  }}
]

Categories:
- qualitative
- quantitative
- mixed
- computational
- design_science

Text:
\"\"\"
{text[:3000]}
\"\"\"
"""
    return safe_json_parse(call_llm(prompt))


def load_existing_methods():
    if not os.path.exists(METHODS_FILE):
        return set()

    with open(METHODS_FILE, "r") as f:
        content = f.read().lower()

    return set(re.findall(r"## (.+)", content))


def write_methods(methods):
    existing = load_existing_methods()

    with open(METHODS_FILE, "a") as f:
        for m in methods:
            name = (m.get("method_name") or "").strip()

            if not name or name.lower() in existing:
                continue

            md = f"""
## {name}

**Category:** {m.get("category", "")}

**Description:**  
{m.get("description", "")}

**When to use:**  
{m.get("when_to_use", "")}

**Limitations:**  
{", ".join(m.get("limitations", []))}

---
"""
            f.write(md)
            existing.add(name.lower())


def get_papers_scholar(query):
    try:
        print(f"\n🔍 Scholar: {query}")
        get_and_dump_scholar_papers(query, JSON_FILE)

        with open(JSON_FILE, "r") as f:
            return json.load(f)

    except Exception as e:
        print(f"Scholar falhou: {e}")
        return []



def main():
    for query in QUERIES:

        papers = get_papers_scholar(query)
        success_downloads = 0

        for paper in tqdm(papers, desc=f"Scholar: {query}"):
            title = paper.get("title") or "paper"

            filename = os.path.join(
                PDF_DIR,
                title[:80].replace("/", "_").replace("\\", "_") + ".pdf"
            )

            if os.path.exists(filename):
                success_downloads += 1
                continue

            success = download_pdf_robust(paper, filename)

            if success:
                success_downloads += 1

                text = extract_text(filename)

                if text.strip():
                    methods = extract_methods(text)
                    write_methods(methods)


        if success_downloads < 2:
            print("\n Usando arXiv fallback...\n")

            paths = download_from_arxiv(query)

            for path in tqdm(paths, desc=f"arXiv: {query}"):
                text = extract_text(path)

                if text.strip():
                    methods = extract_methods(text)
                    write_methods(methods)

        time.sleep(8)  # evita bloqueio


if __name__ == "__main__":
    main()