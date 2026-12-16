import pytest
from langchain_core.documents import Document

from langchain_tidybytetools import MarkdownChunkSplitter

DOC = """# Guide

Intro text.

## Install

Run the command.

```bash
pip install thing
```

## Usage

""" + "\n".join(f"Line {i} of the usage section with some words." for i in range(60)) + """

| Name | Value |
| --- | --- |
| a | 1 |
| b | 2 |
"""


def test_split_text_returns_strings_split_at_headings():
    parts = MarkdownChunkSplitter(chunk_size=400).split_text(DOC)
    assert all(isinstance(p, str) for p in parts)
    assert len(parts) > 3
    assert all(len(p) <= 400 for p in parts)
    assert any(p.startswith("## Install") for p in parts)


def test_code_block_stays_whole():
    parts = MarkdownChunkSplitter(chunk_size=400).split_text(DOC)
    code = [p for p in parts if "pip install thing" in p]
    assert len(code) == 1
    assert code[0].count("```") == 2


def test_documents_get_heading_metadata():
    docs = MarkdownChunkSplitter(chunk_size=400).split_documents(
        [Document(page_content=DOC, metadata={"source": "guide.md", "team": "docs"})]
    )
    assert all(d.metadata["source"] == "guide.md" and d.metadata["team"] == "docs" for d in docs)
    install = next(d for d in docs if "pip install thing" in d.page_content)
    assert install.metadata["heading_path"] == "Guide > Install"
    assert install.metadata["heading_anchor"] == "install"
    assert isinstance(install.metadata["start_line"], int)
    assert [d.metadata["chunk_index"] for d in docs] == list(range(1, len(docs) + 1))
    for d in docs:
        for v in d.metadata.values():
            assert isinstance(v, (str, int, float, bool))


def test_create_documents_with_metadatas_and_mismatch():
    s = MarkdownChunkSplitter(chunk_size=400)
    docs = s.create_documents(["# A\n\ntext", "# B\n\ntext"], metadatas=[{"n": 1}, {"n": 2}])
    assert [d.metadata["n"] for d in docs] == [1, 2]
    with pytest.raises(ValueError):
        s.create_documents(["# A\n\ntext"], metadatas=[{}, {}])


def test_max_tokens_is_enforced():
    s = MarkdownChunkSplitter(max_tokens=60, tokenizer="estimate")
    parts = s.split_text(DOC)
    from md_chunk_lite import count_tokens

    assert all(count_tokens(p, "estimate") <= 60 for p in parts)


def test_table_split_repeats_header():
    rows = "\n".join(f"| row{i} | {i} |" for i in range(80))
    text = "# T\n\n| Name | Value |\n| --- | --- |\n" + rows + "\n"
    parts = MarkdownChunkSplitter(chunk_size=400).split_text(text)
    assert len(parts) > 1
    assert all("| Name | Value |" in p for p in parts)


def test_prefix_path():
    parts = MarkdownChunkSplitter(chunk_size=400, prefix_path=True).split_text(DOC)
    assert any(p.startswith("Guide > Install") for p in parts)


def test_overlap_and_size_validation():
    with pytest.raises(ValueError):
        MarkdownChunkSplitter(chunk_size=100).split_text(DOC)  # lite needs 200 or more
    with pytest.raises(ValueError):
        MarkdownChunkSplitter(chunk_size=300, chunk_overlap=400)
    assert MarkdownChunkSplitter(chunk_size=400, chunk_overlap=50).split_text(DOC)


def test_empty_text():
    assert MarkdownChunkSplitter().split_text("") == []
