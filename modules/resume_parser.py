"""Resume parsing from PDF, DOCX, and TXT files."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
import pdfplumber
from modules.nemotron_client import get_nemotron_client

SKILL_KEYWORDS = {
    "python", "java", "javascript", "typescript", "react", "node", "sql", "aws",
    "azure", "gcp", "docker", "kubernetes", "fastapi", "django", "flask", "streamlit",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "nlp", "machine learning",
    "deep learning", "git", "linux", "mongodb", "postgresql", "redis", "html", "css",
    "c++", "c#", "go", "rust", "kotlin", "swift", "angular", "vue", "spring", "rest",
    "api", "microservices", "agile", "scrum", "ci/cd", "terraform", "ansible",
    "spark", "kafka", "hadoop", "tableau", "power bi", "selenium", "jest", "pytest",
}


def _extract_text_pymupdf(path: str) -> str:
    text_parts: list[str] = []
    with fitz.open(path) as doc:
        for page in doc:
            text_parts.append(page.get_text("text"))
    return "\n".join(text_parts)


def _extract_text_pdfplumber(path: str) -> str:
    text_parts: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_text_docx(path: str) -> str:
    from docx import Document

    doc = Document(path)
    parts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    parts.append(cell.text.strip())
    return "\n".join(parts)


def _extract_text_txt(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def _merge_text(primary: str, secondary: str) -> str:
    if len(secondary) > len(primary):
        return secondary
    return primary if primary.strip() else secondary


def _extract_name(lines: list[str]) -> str:
    for line in lines[:8]:
        cleaned = line.strip()
        if not cleaned:
            continue
        if re.search(r"@|http|linkedin|github|phone|\+?\d{7,}", cleaned, re.I):
            continue
        if 2 <= len(cleaned.split()) <= 5 and cleaned[0].isalpha():
            return cleaned.title()
    return "Candidate"


def _extract_skills(text: str) -> list[str]:
    lowered = text.lower()
    found: list[str] = []
    for skill in sorted(SKILL_KEYWORDS, key=len, reverse=True):
        if skill in lowered and skill.title() not in found:
            found.append(skill.title())
    section_match = re.search(
        r"(?:skills|technical skills|core competencies)\s*[:\-]?\s*(.+?)(?:\n\n|\n[A-Z][a-z]+|\Z)",
        text,
        re.I | re.S,
    )
    if section_match:
        section_text = section_match.group(1)
        tokens = re.split(r"[,|•\n;/]", section_text)
        for token in tokens:
            token = token.strip(" -•")
            if 2 <= len(token) <= 40 and token.title() not in found:
                found.append(token.title())
    return found[:25]


def _extract_technologies(text: str) -> list[str]:
    tech_patterns = [
        r"\b(Python|Java|JavaScript|TypeScript|React|Node\.js|Docker|Kubernetes|AWS|Azure|GCP)\b",
        r"\b(PostgreSQL|MongoDB|Redis|Kafka|Spark|TensorFlow|PyTorch|FastAPI|Django|Flask)\b",
        r"\b(Git|Linux|CI/CD|REST|GraphQL|Microservices|Agile|Scrum)\b",
    ]
    found: list[str] = []
    for pattern in tech_patterns:
        for match in re.findall(pattern, text, re.I):
            label = match if isinstance(match, str) else match[0]
            label = label.strip()
            if label and label.title() not in found:
                found.append(label.title())
    skills = _extract_skills(text)
    for skill in skills:
        if skill not in found:
            found.append(skill)
    return found[:20]


# Lines that must never appear inside an Education block
_EDUCATION_EXCLUDE = re.compile(
    r"\b(objective|summary|profile|about me|career|technical skills?|skills?|proficient|experienced in|seeking|aspir|to obtain|to work|to leverage|responsible|contribute|passionate)\b"
    r"|[,;]{2,}",  # skill-list-style lines
    re.I,
)
# Lines that belong to Education
_EDUCATION_INCLUDE = re.compile(
    r"\b(b\.?tech|m\.?tech|b\.?e\.?|b\.?sc|m\.?sc|mba|ph\.?d|bachelor|master|university|college|degree|cgpa|gpa|percentage|graduated|passing|school|institute|10th|12th|ssc|hsc|board)\b",
    re.I,
)


def _extract_education(text: str) -> list[str]:
    education: list[str] = []

    # Find the section block first
    section_match = re.search(
        r"(?:education|academic background|qualifications)\s*[:\-]?\s*(.+?)"
        r"(?=\n\s*(?:experience|work experience|professional experience|employment|internship"
        r"|skills|technical skills|projects|personal projects|career objective|objective|profile|achievements|certifications)\s*[:\-]?\s*\n|\Z)",
        text,
        re.I | re.S,
    )
    if section_match:
        block = section_match.group(1)
        lines = [line.strip(" \u2022-\t") for line in block.splitlines() if line.strip()]
        for line in lines:
            if len(line) <= 5:
                continue
            # Hard-exclude lines that look like objective/skills content
            if _EDUCATION_EXCLUDE.search(line):
                continue
            # Only keep lines that look educational
            if _EDUCATION_INCLUDE.search(line) or re.search(r"\b\d{4}\b", line):
                education.append(line[:250])

    # Fallback: scan whole document for education-only lines
    if not education:
        for line in text.splitlines():
            stripped = line.strip()
            if len(stripped) <= 10:
                continue
            if _EDUCATION_INCLUDE.search(stripped) and not _EDUCATION_EXCLUDE.search(stripped):
                education.append(stripped[:250])

    return education[:6]


# Lines that indicate a project entry
_PROJECT_SIGNALS = re.compile(
    r"\b(project|built|developed|designed|implemented|created|deployed|trained|fine-tuned|hackathon)\b",
    re.I,
)


def _extract_projects(text: str) -> list[str]:
    projects: list[str] = []

    section_match = re.search(
        r"(?:projects?|personal projects?|key projects?|academic projects?)\s*[:\-]?\s*(.+?)"
        r"(?=\n\s*(?:experience|work experience|professional experience|employment|internship"
        r"|education|skills|technical skills|career objective|objective|achievements|certifications)\s*[:\-]?\s*\n|\Z)",
        text,
        re.I | re.S,
    )
    if section_match:
        block = section_match.group(1)
        lines = block.splitlines()
        for line in lines:
            stripped = line.strip(" \u2022\t")
            # Skip blank, short, or pure-bullet description lines
            if len(stripped) <= 4:
                continue
            # A project "name" line is typically short (≤80 chars) and not starting with - or •
            is_name_line = (
                not stripped.startswith("-")
                and not stripped.startswith("•")
                and len(stripped) <= 80
            )
            # A description line starts with - or • or is very long
            is_description = stripped.startswith("-") or stripped.startswith("•")

            if is_name_line:
                projects.append(stripped[:200])
            elif is_description and not projects:
                # No name lines found yet — fall back to including descriptions
                projects.append(stripped.lstrip("- •").strip()[:200])

    # Fallback: look for lines with project keywords
    if not projects:
        for line in text.splitlines():
            stripped = line.strip()
            if _PROJECT_SIGNALS.search(stripped) and len(stripped) > 10:
                projects.append(stripped[:200])


    return projects[:8]


# Lines that belong to real professional experience
_EXPERIENCE_SIGNALS = re.compile(
    r"\b(intern|internship|trainee|apprentice|worked at|employed|employment"
    r"|software engineer|developer|analyst|consultant|manager|associate"
    r"|research assistant|teaching assistant|full.?time|part.?time|freelance|contract)\b",
    re.I,
)
# Lines that look like project content — exclude from experience
_EXPERIENCE_EXCLUDE = re.compile(
    r"\b(project|built|developed|designed|implemented|created|trained|deployed"
    r"|hackathon|academic|college project|shap|whisper|streamlit app|predictor|chatbot)\b",
    re.I,
)


def _extract_experience(text: str) -> list[str]:
    experience: list[str] = []

    section_match = re.search(
        r"(?:experience|work experience|professional experience|internship|employment)\s*[:\-]?\s*(.+?)"
        r"(?=\n\s*(?:education|academic|skills|technical skills|projects|personal projects|career objective|objective|achievements|certifications)\s*[:\-]?\s*\n|\Z)",
        text,
        re.I | re.S,
    )
    if section_match:
        block = section_match.group(1)
        # Split into chunks per job entry
        chunks = re.split(
            r"\n(?=[A-Z][^\n]{0,60}(?:\d{4}|present|intern|engineer|developer|analyst|manager))",
            block,
            flags=re.I,
        )
        for chunk in chunks:
            cleaned = " ".join(chunk.split())
            if len(cleaned) <= 20:
                continue
            # Reject chunks that look like projects, not jobs
            if _EXPERIENCE_EXCLUDE.search(cleaned) and not _EXPERIENCE_SIGNALS.search(cleaned):
                continue
            experience.append(cleaned[:300])

    # Fallback: scan for lines with explicit employment signals
    if not experience:
        for line in text.splitlines():
            stripped = line.strip()
            if len(stripped) <= 15:
                continue
            if _EXPERIENCE_SIGNALS.search(stripped) and not _EXPERIENCE_EXCLUDE.search(stripped):
                experience.append(stripped[:300])

    return experience[:8]


def _extract_career_objective(text: str) -> str:
    """Extract the career objective / summary / profile statement."""
    section_match = re.search(
        r"(?:career objective|objective|professional summary|summary|profile|about me)\s*[:\-]?\s*(.+?)"
        r"(?=\n\s*(?:education|experience|skills|technical skills|projects|achievements)\s*[:\-]?\s*\n|\Z)",
        text,
        re.I | re.S,
    )
    if section_match:
        block = section_match.group(1).strip()
        # Return first 400 chars, collapsing whitespace
        return " ".join(block.split())[:400]
    return ""


def _parse_text(raw_text: str) -> dict[str, Any]:
    raw_text = raw_text.strip()
    if not raw_text:
        raise ValueError("Could not extract text from the uploaded resume.")

    # Normalize Windows line endings so all regexes work uniformly
    raw_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")

    # ── DEBUG: show what raw text was extracted ──────────────────────────────
    print("[PARSER-DEBUG] Raw text extracted (first 500 chars):")
    print(raw_text[:500])
    print(f"[PARSER-DEBUG] Total raw text length: {len(raw_text)} chars")

    # ── STEP 1: Always run the reliable regex fallback first ──────────────────
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    regex_result = {
        "name": _extract_name(lines),
        "skills": _extract_skills(raw_text),
        "technologies": _extract_technologies(raw_text),
        "education": _extract_education(raw_text),
        "projects": _extract_projects(raw_text),
        "experience": _extract_experience(raw_text),
        "career_objective": _extract_career_objective(raw_text),
        "achievements": [],
        "raw_text": raw_text,
    }

    print("[PARSER-DEBUG] Regex extraction result:")
    for key, val in regex_result.items():
        if key != "raw_text":
            print(f"  {key}: {val!r}")

    # ── STEP 2: Attempt LLM semantic enrichment ───────────────────────────────
    # Only attempt if the regex got at least some useful content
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
                print("[PARSER-DEBUG] LLM not configured — skipping semantic enrichment.")
                return regex_result

            print("[PARSER-DEBUG] Attempting LLM semantic enrichment...")
            llm_result = client.parse_resume(raw_text)
            print("[PARSER-DEBUG] LLM returned:")
            for key, val in llm_result.items():
                print(f"  {key}: {val!r}")

            # ── STEP 3: Merge — only accept LLM output if it is non-empty ────
            # Never let LLM silently overwrite good regex data with empty lists
            def _use_best(llm_val: list | str, regex_val: list | str) -> list | str:
                """Return LLM value only if it has meaningful content."""
                if isinstance(llm_val, list):
                    meaningful = [v for v in llm_val if v and str(v).strip() and v != "No professional experience found."]
                    return meaningful if meaningful else regex_val
                if isinstance(llm_val, str):
                    return llm_val.strip() if llm_val.strip() else regex_val
                return regex_val

            final = {
                "name": llm_result.get("name", "").strip() or regex_result["name"],
                "career_objective": _use_best(llm_result.get("career_objective", ""), regex_result["career_objective"]),
                "education": _use_best(llm_result.get("education", []), regex_result["education"]),
                "experience": _use_best(llm_result.get("experience", []), regex_result["experience"]),
                "projects": _use_best(llm_result.get("projects", []), regex_result["projects"]),
                "skills": _use_best(llm_result.get("skills", []), regex_result["skills"]),
                "achievements": _use_best(llm_result.get("achievements", []), regex_result["achievements"]),
                # Always keep regex technologies for UI compatibility
                "technologies": regex_result["technologies"],
                "raw_text": raw_text,
            }

            print("[PARSER-DEBUG] Final merged result:")
            for key, val in final.items():
                if key != "raw_text":
                    print(f"  {key}: {val!r}")

            return final

        except Exception as exc:
            print(f"[PARSER-DEBUG] LLM enrichment failed ({type(exc).__name__}: {exc}) — using regex result.")
            return regex_result
    else:
        print("[PARSER-DEBUG] Regex produced no content — returning regex result as-is (may be empty resume).")
        return regex_result



def parse_resume_pdf(path: str) -> dict[str, Any]:
    """Parse a PDF resume and extract structured profile data."""
    pymupdf_text = _extract_text_pymupdf(path)
    pdfplumber_text = _extract_text_pdfplumber(path)
    raw_text = _merge_text(pymupdf_text, pdfplumber_text)
    return _parse_text(raw_text)


def parse_resume_docx(path: str) -> dict[str, Any]:
    """Parse a DOCX resume and extract structured profile data."""
    return _parse_text(_extract_text_docx(path))


def parse_resume_txt(path: str) -> dict[str, Any]:
    """Parse a plain-text resume and extract structured profile data."""
    return _parse_text(_extract_text_txt(path))


def parse_resume(path: str) -> dict[str, Any]:
    """Parse a resume file based on extension."""
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        return parse_resume_pdf(path)
    if suffix in {".docx", ".doc"}:
        if suffix == ".doc":
            raise ValueError("Legacy .doc files are not supported. Please upload .docx, .pdf, or .txt.")
        return parse_resume_docx(path)
    if suffix == ".txt":
        return parse_resume_txt(path)
    raise ValueError(f"Unsupported file type: {suffix}. Upload PDF, DOCX, or TXT.")
