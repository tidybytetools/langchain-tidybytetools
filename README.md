# langchain-tidybytetools

[![PyPI version](https://img.shields.io/pypi/v/langchain-tidybytetools)](https://pypi.org/project/langchain-tidybytetools/)
[![License: MIT](https://img.shields.io/github/license/tidybytetools/langchain-tidybytetools)](LICENSE)
[![Python versions](https://img.shields.io/pypi/pyversions/langchain-tidybytetools)](https://pypi.org/project/langchain-tidybytetools/)

**Get clean Markdown and real tables out of PDFs for your LangChain app. Free, runs on your computer, nothing is uploaded.**

Most PDF loaders give you one long blob of text. Tables turn into a mess of numbers, and your RAG answers get the numbers wrong. This package gives you:

- **PdfTablesLoader**: one Document per table, as a Markdown table or CSV. Works on tables with lines and tables with no lines.
- **Doc2MdLoader**: a PDF or HTML file as clean Markdown. Headings, lists and tables stay. Menus, footers and page numbers go.
- **MarkdownChunkSplitter**: splits Markdown at its headings. Code blocks and tables are not cut in half. Each chunk knows its heading path.

```bash
pip install langchain-tidybytetools
```

## What you get

```python
from langchain_tidybytetools import PdfTablesLoader

docs = PdfTablesLoader("report.pdf").load()
print(docs[0].page_content)
print(docs[0].metadata)
```

```text
| Region | Q1 | Q2 |
| --- | --- | --- |
| North | 1,200 | 1,350 |
| South | 980 | (40) |
{'source': 'report.pdf', 'page': 1, 'table_index': 1, 'rows': 3, 'columns': 3}
```

Split a long Markdown file for embeddings, with the heading path on every chunk:

```python
from langchain_tidybytetools import Doc2MdLoader, MarkdownChunkSplitter

docs = Doc2MdLoader("handbook.pdf").load()
chunks = MarkdownChunkSplitter(chunk_size=1500).split_documents(docs)
print(chunks[1].metadata["heading_path"])   # Setup > Config
```

## When to use it

- You build RAG over reports, invoices, price lists or manuals, and the answers depend on table numbers.
- You want PDF and HTML in one loader, with the same Markdown output.
- You do not want to send files to a cloud API, or pay per page while testing.

It does **not** read scanned images unless you install an OCR engine (see [doc2md-lite](https://github.com/tidybytetools/doc2md-lite)). Scanned pages are skipped with a warning, never silently.

## Settings

| Class | Setting | Default | What it does |
| --- | --- | --- | --- |
| PdfTablesLoader | pages | all | Pages to read, like "1-3,5" |
| PdfTablesLoader | strategy | "auto" | "lines" for ruled tables only, "text" for tables with no lines |
| PdfTablesLoader | output | "markdown" | "markdown" or "csv" |
| Doc2MdLoader | tables | "auto" | How tables are found |
| Doc2MdLoader | keep_headers | False | Keep page headers and footers |
| MarkdownChunkSplitter | chunk_size | 1500 | Largest chunk in characters |
| MarkdownChunkSplitter | max_tokens | None | Largest chunk in tokens (uses tiktoken if installed) |
| MarkdownChunkSplitter | prefix_path | False | Start each chunk with its heading path |

Both loaders accept one path or a list of paths. Files over 200 MB are refused (change `langchain_tidybytetools.loaders.MAX_FILE_MB` if you need more). Missing files raise a clear `FileNotFoundError`.

## Benchmark

We test our free tools against popular free tools on the same messy files, and publish every result, wins and losses. From the Dec 21, 2026 run:

| Job | Tidy Byte Tools | Compared with |
| --- | --- | --- |
| PDF to Markdown, cold start | 0.08 s (doc2md-lite) | 8 s (Docling) |
| Running headers, footers and watermarks left in PDFs | 0 of 12 | 3 of 12 (Docling) |
| PDF table cells in the right place | 100% | 83.3% (Docling) |
| Markdown chunking: broken tables / broken code blocks | 0 / 0 (md-chunk-lite) | 20 / 10 (LangChain header + recursive splitter) |

See the full results and method at [tidybytetools.com/benchmarks](https://tidybytetools.com/benchmarks/?utm_source=github&utm_medium=readme&utm_campaign=langchain-tidybytetools).

## Need more?

Built on our free tools [pdf-table-pull-lite](https://github.com/tidybytetools/pdf-table-pull-lite), [doc2md-lite](https://github.com/tidybytetools/doc2md-lite) and [md-chunk-lite](https://github.com/tidybytetools/md-chunk-lite).
For big batches in the cloud, scanned PDFs and Excel output, use the paid versions on Apify: [PDF Table Pull](https://apify.com/tidybytetools/pdf-table-pull), [Doc to Markdown](https://apify.com/tidybytetools/doc-to-markdown), [Markdown RAG Chunker](https://apify.com/tidybytetools/markdown-rag-chunker). Try them in your browser first at [tidybytetools.com/tools](https://tidybytetools.com/tools/).

## More from Tidy Byte Tools

- Website and free browser tools: [tidybytetools.com](https://tidybytetools.com/?utm_source=github&utm_medium=readme&utm_campaign=langchain-tidybytetools) · [tidybytetools.com/tools](https://tidybytetools.com/tools/?utm_source=github&utm_medium=readme&utm_campaign=langchain-tidybytetools)
- Benchmark: [tidybytetools.com/benchmarks](https://tidybytetools.com/benchmarks/?utm_source=github&utm_medium=readme&utm_campaign=langchain-tidybytetools)
- MCP servers for AI helpers: [MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=tidybytetools)
- n8n: [n8n-nodes-tidybytetools](https://github.com/tidybytetools/n8n-nodes-tidybytetools)
- LlamaIndex: [llama-index-tidybytetools](https://github.com/tidybytetools/llama-index-tidybytetools)

## License

MIT. Made by Tidy Byte Tools.
