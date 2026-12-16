import warnings
from pathlib import Path

import pytest
from langchain_core.documents import Document

from langchain_tidybytetools import Doc2MdLoader, PdfTablesLoader
from langchain_tidybytetools.loaders import rows_to_csv, rows_to_markdown

FIX = Path(__file__).parent / "fixtures"
PDF = str(FIX / "sample-table.pdf")


def test_doc2md_pdf_one_document():
    docs = Doc2MdLoader(PDF).load()
    assert len(docs) == 1
    d = docs[0]
    assert isinstance(d, Document)
    assert d.page_content.startswith("# Quarterly report")
    assert "| Region | Q1 | Q2 |" in d.page_content
    assert d.metadata["source"] == PDF
    assert d.metadata["file_type"] == "pdf"
    assert d.metadata["tables"] == 4
    assert d.metadata["headings"] == 1
    assert d.metadata["scanned_pages"] == []


def test_doc2md_html_drops_menus(tmp_path):
    f = tmp_path / "page.html"
    f.write_text(
        "<html><head><title>T</title></head><body><nav>Home | Pricing</nav>"
        "<main><h1>Guide</h1><p>Hello <b>world</b>.</p><ul><li>one</li><li>two</li></ul></main>"
        "<footer>Copyright</footer></body></html>",
        encoding="utf-8",
    )
    (doc,) = Doc2MdLoader(f).load()
    assert "# Guide" in doc.page_content
    assert "Hello **world**." in doc.page_content
    assert "- one" in doc.page_content
    assert "Pricing" not in doc.page_content
    assert "Copyright" not in doc.page_content
    assert doc.metadata["file_type"] == "html"


def test_doc2md_many_files_and_lazy(tmp_path):
    a = tmp_path / "a.html"
    b = tmp_path / "b.html"
    a.write_text("<main><h1>A</h1></main>", encoding="utf-8")
    b.write_text("<main><h1>B</h1></main>", encoding="utf-8")
    it = Doc2MdLoader([a, str(b)]).lazy_load()
    assert next(it).page_content.startswith("# A")
    assert next(it).page_content.startswith("# B")


def test_doc2md_errors(tmp_path):
    with pytest.raises(FileNotFoundError):
        Doc2MdLoader(tmp_path / "missing.pdf").load()
    other = tmp_path / "x.docx"
    other.write_bytes(b"PK")
    with pytest.raises(ValueError, match="pdf and .html only"):
        Doc2MdLoader(other).load()
    with pytest.raises(ValueError):
        Doc2MdLoader([])


def test_tables_one_document_per_table():
    docs = PdfTablesLoader(PDF).load()
    assert len(docs) == 4
    first = docs[0]
    assert first.page_content.splitlines()[0] == "| Region | Q1 | Q2 |"
    assert first.metadata == {
        "source": PDF, "page": 1, "table_index": 1, "rows": 3, "columns": 3,
    }
    assert [d.metadata["page"] for d in docs] == [1, 1, 2, 3]


def test_tables_page_selection_and_csv():
    docs = PdfTablesLoader(PDF, pages="1", output="csv").load()
    assert len(docs) == 2
    assert docs[1].page_content == "Item,Qty\nBolts,500\nNuts,750\n"


def test_tables_bad_options():
    with pytest.raises(ValueError):
        PdfTablesLoader(PDF, output="xml")
    with pytest.raises(ValueError):
        PdfTablesLoader(PDF, strategy="nope").load()


def test_no_warning_on_text_pdf():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        PdfTablesLoader(PDF).load()


def test_markdown_table_escapes_cells():
    md = rows_to_markdown([["a|b", "c"], ["line\nbreak", None, "extra"]])
    lines = md.splitlines()
    assert lines[0] == "| a\\|b | c |  |"
    assert lines[2] == "| line break |  | extra |"


def test_csv_quotes_commas():
    assert rows_to_csv([["a,b", "c"]]) == '"a,b",c\n'


def test_size_limit(tmp_path, monkeypatch):
    import pytest
    from langchain_tidybytetools import loaders

    f = tmp_path / "big.html"
    f.write_text("<p>hi</p>" * 200)
    monkeypatch.setattr(loaders, "MAX_FILE_MB", 0)
    with pytest.raises(ValueError, match="limit"):
        loaders.Doc2MdLoader(str(f)).load()
