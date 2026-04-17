"""Document parsing and chunking service."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Chunk:
    """A chunk of text from a document."""
    text: str
    chunk_index: int
    total_chunks: int
    metadata: dict


@dataclass
class ParsedDocument:
    """Parsed document with text content and metadata."""
    title: str
    text: str
    metadata: dict


class DocumentParser(ABC):
    """Abstract base class for document parsers."""

    @abstractmethod
    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        """Parse document content and extract text."""
        pass


class PDFParser(DocumentParser):
    """PDF document parser using PyMuPDF."""

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        import fitz
        import io
        doc = fitz.open(stream=content, filetype="pdf")
        text_parts = []
        for page in doc:
            text_parts.append(page.get_text())
        page_count = len(doc)
        doc.close()
        return ParsedDocument(
            title=filename.replace(".pdf", ""),
            text="\n\n".join(text_parts),
            metadata={"page_count": page_count, "source": filename},
        )


class HTMLParser(DocumentParser):
    """HTML document parser using BeautifulSoup."""

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(content, "html.parser")
        text = soup.get_text(separator="\n", strip=True)
        title_tag = soup.find("title")
        return ParsedDocument(
            title=title_tag.string if title_tag else filename,
            text=text,
            metadata={"source": filename},
        )


class DOCXParser(DocumentParser):
    """DOCX document parser using python-docx."""

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        from docx import Document
        import io
        doc = Document(io.BytesIO(content))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return ParsedDocument(
            title=filename.replace(".docx", "").replace(".doc", ""),
            text="\n\n".join(paragraphs),
            metadata={"paragraph_count": len(paragraphs), "source": filename},
        )


class PlainTextParser(DocumentParser):
    """Plain text parser."""

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        text = content.decode("utf-8", errors="replace")
        return ParsedDocument(
            title=filename,
            text=text,
            metadata={"source": filename},
        )


class ParserFactory:
    """Factory for creating appropriate parser based on file type."""

    _parsers: dict[str, type[DocumentParser]] = {
        "application/pdf": PDFParser,
        "text/html": HTMLParser,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": DOCXParser,
        "application/msword": DOCXParser,
        "text/plain": PlainTextParser,
    }

    _extension_parsers: dict[str, type[DocumentParser]] = {
        ".pdf": PDFParser,
        ".html": HTMLParser,
        ".htm": HTMLParser,
        ".docx": DOCXParser,
        ".doc": DOCXParser,
        ".txt": PlainTextParser,
    }

    @classmethod
    def get_parser(cls, content_type: str | None, filename: str) -> DocumentParser:
        """Get appropriate parser for file type."""
        if content_type:
            for mime_type, parser_class in cls._parsers.items():
                if content_type.startswith(mime_type.split("/")[0]):
                    return parser_class()
            if content_type in cls._parsers:
                return cls._parsers[content_type]()
        ext = Path(filename).suffix.lower()
        for extension, parser_class in cls._extension_parsers.items():
            if ext == extension:
                return parser_class()
        return PlainTextParser()


class ChunkingService:
    """Service for chunking documents into smaller pieces."""

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 64):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    async def chunk_text(self, text: str, metadata: dict | None = None) -> list[Chunk]:
        """Split text into overlapping chunks."""
        if not text.strip():
            return []
        metadata = metadata or {}
        chunks = []
        start = 0
        text_len = len(text)
        chunk_index = 0
        while start < text_len:
            end = start + self.chunk_size
            chunk_text = text[start:end]
            chunks.append(Chunk(
                text=chunk_text,
                chunk_index=chunk_index,
                total_chunks=0,
                metadata={**metadata},
            ))
            chunk_index += 1
            start += self.chunk_size - self.chunk_overlap
        total = len(chunks)
        for chunk in chunks:
            chunk.total_chunks = total
        return chunks

    async def chunk_document(self, parsed_doc: ParsedDocument) -> list[Chunk]:
        """Chunk a parsed document."""
        return await self.chunk_text(
            text=parsed_doc.text,
            metadata={"title": parsed_doc.title, **parsed_doc.metadata},
        )