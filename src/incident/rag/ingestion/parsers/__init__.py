import re
from pathlib import Path


def parse_markdown(content: str) -> list[dict]:
    sections: list[dict] = []
    current_section = "Introduction"
    current_content: list[str] = []

    for line in content.splitlines():
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            if current_content:
                sections.append({"section": current_section, "content": "\n".join(current_content).strip()})
            current_section = heading.group(2).strip()
            current_content = []
        else:
            current_content.append(line)

    if current_content:
        sections.append({"section": current_section, "content": "\n".join(current_content).strip()})

    if not sections:
        sections.append({"section": "Content", "content": content})
    return sections


def parse_pdf(file_path: str) -> list[dict]:
    from pypdf import PdfReader

    reader = PdfReader(file_path)
    sections = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            sections.append({"section": f"Page {i + 1}", "content": text.strip(), "page_number": i + 1})
    return sections


def parse_docx(file_path: str) -> list[dict]:
    from docx import Document as DocxDocument

    doc = DocxDocument(file_path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    content = "\n\n".join(paragraphs)
    return [{"section": "Document", "content": content}]


def parse_file(path: str, content: str | None = None) -> list[dict]:
    suffix = Path(path).suffix.lower()
    if suffix in (".md", ".markdown", ".txt"):
        return parse_markdown(content or Path(path).read_text(encoding="utf-8"))
    if suffix == ".pdf":
        return parse_pdf(path)
    if suffix in (".docx", ".doc"):
        return parse_docx(path)
    return parse_markdown(content or Path(path).read_text(encoding="utf-8"))
