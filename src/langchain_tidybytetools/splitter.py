"""A LangChain text splitter for Markdown, built on md-chunk-lite."""

from __future__ import annotations

from typing import Any, Callable, List, Optional, Union

from langchain_core.documents import Document
from langchain_text_splitters import TextSplitter


class MarkdownChunkSplitter(TextSplitter):
    """Split Markdown at its headings, keeping code blocks and tables whole when they fit.

    A table that has to be split is cut by rows and the header row is repeated in each
    piece. A code block that has to be split is cut at line ends and the fence is
    reopened. Sizes are in characters, or in tokens if you set max_tokens.

    Each chunk's Document metadata gets: heading_path (headings joined with " > "),
    heading_anchor, start_line, end_line, chunk_index, part and parts. Values are plain
    strings and numbers, so vector stores accept them.

    Args:
        chunk_size: Largest chunk in characters (200 or more). Ignored if max_tokens is set.
        chunk_overlap: Characters repeated from the end of the previous chunk (at most half of chunk_size).
        max_tokens: Largest chunk in tokens (16 or more). Uses tiktoken if installed, else an estimate.
        tokenizer: "auto", "estimate", "cl100k_base", "o200k_base", or your own function text -> number.
        prefix_path: Start each chunk with its heading path, which helps retrieval.
    """

    def __init__(
        self,
        chunk_size: int = 1500,
        chunk_overlap: int = 0,
        *,
        max_tokens: Optional[int] = None,
        tokenizer: Union[str, Callable[[str], int]] = "auto",
        prefix_path: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(chunk_size=chunk_size, chunk_overlap=chunk_overlap, **kwargs)
        self.max_tokens = max_tokens
        self.tokenizer = tokenizer
        self.prefix_path = prefix_path

    def _chunks(self, text: str, source: str = "") -> list[dict]:
        import md_chunk_lite

        kwargs: dict[str, Any] = dict(
            overlap_chars=self._chunk_overlap, source=source, prefix_path=self.prefix_path
        )
        if self.max_tokens is not None:
            kwargs.update(max_tokens=self.max_tokens, tokenizer=self.tokenizer)
        else:
            kwargs.update(max_chars=self._chunk_size)
        return md_chunk_lite.chunk_markdown(text, **kwargs)

    def split_text(self, text: str) -> List[str]:
        return [c["text"] for c in self._chunks(text)]

    def create_documents(
        self, texts: List[str], metadatas: Optional[List[dict]] = None
    ) -> List[Document]:
        if metadatas is not None and len(metadatas) != len(texts):
            raise ValueError("metadatas must have the same length as texts")
        docs: List[Document] = []
        for i, text in enumerate(texts):
            base = dict(metadatas[i]) if metadatas else {}
            source = str(base.get("source", ""))
            for c in self._chunks(text, source):
                meta = dict(base)
                meta.update(
                    heading_path=" > ".join(c["heading_path"]),
                    heading_anchor=c["anchor"],
                    start_line=c["start_line"],
                    end_line=c["end_line"],
                    chunk_index=c["index"],
                    part=c["part"],
                    parts=c["parts"],
                )
                if self._add_start_index:
                    meta["start_index"] = text.find(c["text"])
                docs.append(Document(page_content=c["text"], metadata=meta))
        return docs
