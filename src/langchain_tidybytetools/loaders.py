"""Document loaders. They run on your computer: no network calls, nothing is uploaded."""

from __future__ import annotations

import os
import warnings
from pathlib import Path
from typing import Iterator, Optional, Sequence, Union

from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document

PathLike = Union[str, "os.PathLike[str]"]

# Files bigger than this are refused, so a huge file cannot eat all memory. Change it if you need to.
MAX_FILE_MB = 200


def _as_paths(file_path: Union[PathLike, Sequence[PathLike]]) -> list[str]:
    if isinstance(file_path, (str, os.PathLike)):
        items = [file_path]
    else:
        items = list(file_path)
    if not items:
        raise ValueError("file_path is empty")
    return [os.fspath(p) for p in items]


def _check_exists(path: str) -> None:
    if not Path(path).is_file():
        raise FileNotFoundError(f"No such file: {path}")
    size_mb = Path(path).stat().st_size / (1024 * 1024)
    if size_mb > MAX_FILE_MB:
        raise ValueError(f"{path} is {size_mb:.0f} MB, over the {MAX_FILE_MB} MB limit. Raise MAX_FILE_MB to allow it.")


class Doc2MdLoader(BaseLoader):
    """Load a text PDF or an HTML file as clean Markdown, one Document per file.

    Uses doc2md-lite. Headings, lists and tables are kept; menus, footers and page
    numbers are dropped. Pages that are only a scanned image are read with OCR only
    if an OCR engine is installed (see the doc2md-lite README).

    Metadata: source, file_type, headings, tables, scanned_pages.
    """

    def __init__(
        self,
        file_path: Union[PathLike, Sequence[PathLike]],
        *,
        tables: str = "auto",
        ocr: str = "auto",
        keep_headers: bool = False,
        table_fallback: bool = True,
    ) -> None:
        self.file_paths = _as_paths(file_path)
        self.tables = tables
        self.ocr = ocr
        self.keep_headers = keep_headers
        self.table_fallback = table_fallback

    def lazy_load(self) -> Iterator[Document]:
        import doc2md_lite

        for path in self.file_paths:
            _check_exists(path)
            markdown, info = doc2md_lite.convert(
                path,
                tables=self.tables,
                ocr=self.ocr,
                keep_headers=self.keep_headers,
                table_fallback=self.table_fallback,
            )
            yield Document(
                page_content=markdown,
                metadata={
                    "source": path,
                    "file_type": info.get("type", ""),
                    "headings": info.get("headings", 0),
                    "tables": info.get("tables", 0),
                    "scanned_pages": list(info.get("scanned_pages", [])),
                },
            )


def _md_cell(value: object) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def rows_to_markdown(rows: Sequence[Sequence[object]]) -> str:
    """Render rows as a Markdown table. The first row is the header."""
    width = max(len(r) for r in rows)
    padded = [list(r) + [""] * (width - len(r)) for r in rows]
    head, body = padded[0], padded[1:]
    lines = [
        "| " + " | ".join(_md_cell(c) for c in head) + " |",
        "| " + " | ".join("---" for _ in head) + " |",
    ]
    lines += ["| " + " | ".join(_md_cell(c) for c in r) + " |" for r in body]
    return "\n".join(lines)


def rows_to_csv(rows: Sequence[Sequence[object]]) -> str:
    import csv
    import io

    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(
        [["" if c is None else str(c) for c in r] for r in rows]
    )
    return buf.getvalue()


class PdfTablesLoader(BaseLoader):
    """Load the tables of a text PDF, one Document per table.

    Uses pdf-table-pull-lite. It reads tables with ruled lines and tables with no
    lines at all (found from how the words line up). Pages that are only a scanned
    image have no text layer and are skipped, with a warning.

    Args:
        file_path: One PDF path or a list of paths.
        pages: Page selection such as "1-3,5". Default: all pages.
        strategy: "auto", "lines" (ruled tables only) or "text" (no-line tables only).
        fallback: Let PyMuPDF try a page that looks like a table, if PyMuPDF is installed.
        output: "markdown" (default) or "csv" for the page_content.

    Metadata: source, page, table_index, rows, columns.
    """

    def __init__(
        self,
        file_path: Union[PathLike, Sequence[PathLike]],
        *,
        pages: Optional[str] = None,
        strategy: str = "auto",
        fallback: bool = True,
        output: str = "markdown",
    ) -> None:
        if output not in ("markdown", "csv"):
            raise ValueError('output must be "markdown" or "csv"')
        self.file_paths = _as_paths(file_path)
        self.pages = pages
        self.strategy = strategy
        self.fallback = fallback
        self.output = output

    def lazy_load(self) -> Iterator[Document]:
        import pdf_table_pull_lite

        for path in self.file_paths:
            _check_exists(path)
            tables, scanned = pdf_table_pull_lite.extract(
                path, pages=self.pages, strategy=self.strategy, fallback=self.fallback
            )
            if scanned:
                warnings.warn(
                    f"{path}: page(s) {', '.join(map(str, scanned))} are scanned images with no text layer and were skipped.",
                    stacklevel=2,
                )
            for t in tables:
                rows = t["rows"]
                render = rows_to_markdown if self.output == "markdown" else rows_to_csv
                yield Document(
                    page_content=render(rows),
                    metadata={
                        "source": path,
                        "page": t["page"],
                        "table_index": t["index"],
                        "rows": len(rows),
                        "columns": max(len(r) for r in rows),
                    },
                )
