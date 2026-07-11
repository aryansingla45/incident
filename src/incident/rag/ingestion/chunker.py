def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if end < len(text):
            last_space = chunk.rfind(" ")
            if last_space > chunk_size // 2:
                chunk = chunk[:last_space]
                end = start + last_space
        chunks.append(chunk.strip())
        next_start = end - overlap
        if next_start <= start:
            next_start = end
        start = next_start
        if end >= len(text):
            break
    return [c for c in chunks if c]


def chunk_sections(sections: list[dict], chunk_size: int = 800, overlap: int = 100) -> list[dict]:
    chunks: list[dict] = []
    for section in sections:
        section_name = section.get("section", "Content")
        for i, chunk in enumerate(chunk_text(section["content"], chunk_size, overlap)):
            chunks.append({
                "section": section_name,
                "content": chunk,
                "page_number": section.get("page_number"),
                "chunk_index": len(chunks),
            })
    return chunks
