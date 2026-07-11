import pytest

from incident.rag.ingestion.chunker import chunk_sections, chunk_text
from incident.rag.ingestion.parsers import parse_markdown


def test_parse_markdown():
    content = "# Runbook\n\n## Restart\n\nRestart the service.\n\n## Rollback\n\nRollback deploy."
    sections = parse_markdown(content)
    assert len(sections) >= 2
    assert sections[0]["section"] == "Runbook" or sections[0]["section"] == "Restart"


def test_chunk_text():
    text = "word " * 500
    chunks = chunk_text(text.strip(), chunk_size=100, overlap=20)
    assert len(chunks) > 1


def test_chunk_sections():
    sections = [{"section": "Intro", "content": "Hello world " * 50}]
    chunks = chunk_sections(sections, chunk_size=100)
    assert len(chunks) >= 1
