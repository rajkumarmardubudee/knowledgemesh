import asyncio
import io
import re
import zipfile
from xml.etree import ElementTree

from knowledgemesh.core.exceptions import ApiError
from knowledgemesh.ingestion.domain.models import DocumentFormat, ParsedDocument
from knowledgemesh.ingestion.domain.ports import DocumentParser


class ParserRegistry:
    def __init__(self) -> None:
        parsers: list[DocumentParser] = [
            PdfParser(),
            DocxParser(),
            TxtParser(),
            MarkdownParser(),
        ]
        self._parsers = {parser.supported_format: parser for parser in parsers}

    def get(self, document_format: DocumentFormat) -> DocumentParser:
        try:
            return self._parsers[document_format]
        except KeyError as exc:
            raise ApiError(
                code="unsupported_document_format",
                message="Unsupported document format.",
                status_code=422,
                details={"format": document_format.value},
            ) from exc


class TxtParser:
    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.TXT

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        text = await asyncio.to_thread(_decode_text, content)
        return ParsedDocument(text=text, title=_filename_title(filename), parser_name="txt")


class MarkdownParser:
    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.MARKDOWN

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        raw = await asyncio.to_thread(_decode_text, content)
        title = _extract_markdown_title(raw) or _filename_title(filename)
        text = _strip_markdown_noise(raw)
        return ParsedDocument(text=text, title=title, parser_name="markdown")


class PdfParser:
    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.PDF

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        return await asyncio.to_thread(self._parse_sync, content, filename)

    def _parse_sync(self, content: bytes, filename: str) -> ParsedDocument:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ApiError(
                code="pdf_parser_not_installed",
                message="Install pypdf to parse PDF documents.",
                status_code=500,
            ) from exc

        reader = PdfReader(io.BytesIO(content))
        pages = [(page.extract_text() or "") for page in reader.pages]
        metadata = reader.metadata or {}
        title = str(metadata.get("/Title") or _filename_title(filename))
        author = metadata.get("/Author")
        return ParsedDocument(
            text="\n\n".join(page.strip() for page in pages if page.strip()),
            title=title,
            page_count=len(reader.pages),
            author=str(author) if author else None,
            parser_name="pypdf",
            metadata={"pdf_encrypted": bool(reader.is_encrypted)},
        )


class DocxParser:
    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.DOCX

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        return await asyncio.to_thread(self._parse_sync, content, filename)

    def _parse_sync(self, content: bytes, filename: str) -> ParsedDocument:
        try:
            import docx
        except ImportError:
            return self._parse_with_zip(content, filename)

        document = docx.Document(io.BytesIO(content))
        paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
        properties = document.core_properties
        return ParsedDocument(
            text="\n\n".join(paragraphs),
            title=properties.title or _filename_title(filename),
            author=properties.author,
            parser_name="python-docx",
            metadata={"paragraph_count": len(paragraphs)},
        )

    def _parse_with_zip(self, content: bytes, filename: str) -> ParsedDocument:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            xml = archive.read("word/document.xml")
        root = ElementTree.fromstring(xml)
        namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        texts = [node.text for node in root.findall(".//w:t", namespace) if node.text]
        return ParsedDocument(
            text=" ".join(texts),
            title=_filename_title(filename),
            parser_name="docx-zip",
            metadata={"paragraph_count": None},
        )


def _decode_text(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="replace")


def _filename_title(filename: str) -> str:
    return filename.rsplit("/", maxsplit=1)[-1].rsplit("\\", maxsplit=1)[-1].rsplit(".", maxsplit=1)[0]


def _extract_markdown_title(text: str) -> str | None:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return None


def _strip_markdown_noise(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s{0,3}[-*_]{3,}\s*$", " ", text, flags=re.MULTILINE)
    return text
