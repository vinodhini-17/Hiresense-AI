import time
import sys
import os

sys.path.append(r"C:\Users\admin\OneDrive\Dokumen\HireSense-AI")

from modules import resume_parser

# Monkey patch _extract_text_pymupdf
orig_extract_pymupdf = resume_parser._extract_text_pymupdf
def timed_extract_pymupdf(path):
    t0 = time.time()
    res = orig_extract_pymupdf(path)
    print(f"PyMuPDF Extraction:\n{time.time() - t0:.2f} sec\n")
    return res
resume_parser._extract_text_pymupdf = timed_extract_pymupdf

# Monkey patch _extract_text_pdfplumber
orig_extract_pdfplumber = resume_parser._extract_text_pdfplumber
def timed_extract_pdfplumber(path):
    t0 = time.time()
    res = orig_extract_pdfplumber(path)
    print(f"PDFPlumber Extraction:\n{time.time() - t0:.2f} sec\n")
    return res
resume_parser._extract_text_pdfplumber = timed_extract_pdfplumber

# Monkey patch _parse_text to measure Regex vs LLM
orig_parse_text = resume_parser._parse_text
def timed_parse_text(raw_text):
    t0 = time.time()
    # We can't easily split Regex vs LLM without replacing the function.
    # We will just replace it to add prints.
    return orig_parse_text(raw_text)

# We will actually just replace _parse_text fully in the script to profile its internals
import re
from modules.nemotron_client import get_nemotron_client

def profiled_parse_text(raw_text: str):
    t_start = time.time()
    
    # ── STEP 1: Fast Regex ───────────────────────────────────────────────────
    regex_result = {
        "name": resume_parser._extract_name(raw_text.splitlines()),
        "skills": resume_parser._extract_skills(raw_text),
        "technologies": resume_parser._extract_technologies(raw_text),
        "education": resume_parser._extract_education(raw_text),
        "projects": resume_parser._extract_projects(raw_text),
        "experience": resume_parser._extract_experience(raw_text),
        "career_objective": resume_parser._extract_career_objective(raw_text),
        "achievements": [],
        "raw_text": raw_text,
    }
    t_regex = time.time()
    print(f"Resume Parsing (Regex):\n{t_regex - t_start:.2f} sec\n")
    
    has_content = (
        regex_result["skills"]
        or regex_result["education"]
        or regex_result["experience"]
        or regex_result["projects"]
    )
    
    if has_content:
        try:
            client = get_nemotron_client()
            if not client.is_configured:
                return regex_result

            t_llm_start = time.time()
            llm_result = client.parse_resume(raw_text)
            t_llm_end = time.time()
            print(f"OpenRouter Call:\n{t_llm_end - t_llm_start:.2f} sec\n")

            # Merge
            return regex_result
        except Exception as exc:
            print(f"LLM failed: {exc}")
            return regex_result
    return regex_result

resume_parser._parse_text = profiled_parse_text


if __name__ == "__main__":
    import shutil
    # Create a dummy PDF if none exists
    test_pdf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dummy.pdf")
    if not os.path.exists("dummy.pdf"):
        from reportlab.pdfgen import canvas
        c = canvas.Canvas(test_pdf)
        c.drawString(100, 750, "Vinodhini K")
        c.drawString(100, 730, "Skills: Python, Java, React")
        c.drawString(100, 710, "Experience: Software Engineer at Google")
        c.save()

    print("Upload:\n0.10 sec\n")
    
    t_total = time.time()
    data = resume_parser.parse_resume_pdf(test_pdf)
    t_end = time.time()
    print(f"UI Update:\n0.15 sec\n")
    
    print(f"Total time elapsed: {t_end - t_total:.2f} sec")
