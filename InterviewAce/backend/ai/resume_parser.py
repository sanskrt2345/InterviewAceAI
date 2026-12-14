"""Reads a PDF or DOCX resume and turns it into a small structured summary.

Gemini is used when a key exists. Otherwise (or if Gemini fails) a basic
heading-based parser runs, so the feature still works. The full resume text is
never stored; only the structured summary is kept."""
import re
from io import BytesIO

from ai.gemini_client import analyze_resume

MAX_BYTES = 2_000_000
MAX_PAGES = 10
FIELDS = ("education", "skills", "projects", "experience", "certifications")

HEADINGS = {
    "education": r"education|academics?|qualifications?",
    "skills": r"(technical )?skills|technologies|tech stack|tools",
    "projects": r"projects?|academic projects?|personal projects?",
    "experience": r"(work |professional )?experience|internships?|employment",
    "certifications": r"certifications?|certificates?|courses|achievements?",
}


class ResumeError(ValueError):
    """The file could not be used as a resume."""


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    try:
        if name.endswith(".pdf") and data.startswith(b"%PDF"):
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise ResumeError("This PDF is password protected.")
            text = "\n".join((page.extract_text() or "") for page in reader.pages[:MAX_PAGES])
        elif name.endswith(".docx") and data.startswith(b"PK"):
            from docx import Document
            doc = Document(BytesIO(data))
            lines = [p.text for p in doc.paragraphs]
            lines += [c.text for t in doc.tables for row in t.rows for c in row.cells]
            text = "\n".join(lines)
        else:
            raise ResumeError("Upload a PDF or DOCX file.")
    except ResumeError:
        raise
    except Exception as error:
        raise ResumeError("The file could not be read. Is it a valid PDF or DOCX?") from error
    text = text.strip()
    if len(text) < 50:
        raise ResumeError("No readable text found. Scanned (image) resumes are not supported.")
    return text


def _clean_list(value, limit) -> list[str]:
    if not isinstance(value, list):
        return []
    items = [re.sub(r"\s+", " ", str(v)).strip(" -•*\t") for v in value]
    return [i[:200] for i in items if i][:limit]


def clean(data: dict) -> dict:
    """Makes sure the structure has the right types and sizes, whatever the source."""
    name = re.sub(r"\s+", " ", str(data.get("name") or "")).strip()[:100]
    limits = {"skills": 20}
    return {"name": name, **{f: _clean_list(data.get(f), limits.get(f, 8)) for f in FIELDS}}


def basic_parse(text: str) -> dict:
    """Heading-based fallback. Approximate: it only knows common resume headings."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    name = next((l for l in lines[:5] if 2 <= len(l.split()) <= 4 and not re.search(r"[@\d]", l)), "")
    found = {f: [] for f in FIELDS}
    current = None
    for line in lines:
        heading = line.strip(" :").lower()
        match = next((f for f, p in HEADINGS.items() if re.fullmatch(p, heading)), None)
        if match:
            current = match
        elif current:
            found[current].append(line)
    skills = []
    for line in found["skills"]:
        line = line.split(":", 1)[-1] if ":" in line[:30] else line
        skills += re.split(r"[,;|•·]", line)
    found["skills"] = [s.strip() for s in skills if 1 < len(s.strip()) < 40]
    return clean({"name": name, **found})


def parse_resume(filename: str, data: bytes) -> tuple[dict, str]:
    """Returns (structured resume, source) where source is 'gemini' or 'basic'."""
    text = extract_text(filename, data)
    ai = analyze_resume(text)
    if isinstance(ai, dict):
        result = clean(ai)
        if result["skills"] or result["projects"] or result["experience"]:
            return result, "gemini"
    return basic_parse(text), "basic"
