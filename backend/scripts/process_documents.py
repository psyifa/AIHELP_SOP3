"""
PDF SKD Extraction Pipeline
Input  : backend/data/raw
Output : backend/data/processed

- Text-based PDF
- Table-heavy PDF
- OCR fallback (image-based)
- Structured for RAG / Chatbot SOP
"""

import re
import json
import gc
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime

import pdfplumber
import camelot
import pytesseract
from pdf2image import convert_from_path


# =====================================================
# CONFIG (FINAL – SESUAI STRUKTUR KAMU)
# =====================================================
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RAW_OUTPUT = OUTPUT_DIR / "skd_raw.json"
CHUNKS_OUTPUT = OUTPUT_DIR / "skd_chunks.json"
MARKDOWN_OUTPUT = OUTPUT_DIR / "skd_documents.md"

CHUNK_SIZE = 800
OVERLAP = 150


# =====================================================
# DATA STRUCTURES
# =====================================================
@dataclass
class DocumentMetadata:
    filename: str
    document_type: str
    document_number: Optional[str]
    title: str
    date_extracted: str
    total_sections: int
    total_paragraphs: int
    word_count: int
    has_tables: bool


@dataclass
class DocumentSection:
    section_id: str
    section_title: str
    section_number: Optional[str]
    content: str
    subsections: List[str]
    word_count: int


@dataclass
class TextChunk:
    chunk_id: str
    document_filename: str
    document_type: str
    document_title: str
    section_reference: Optional[str]
    content: str
    word_count: int
    char_count: int
    metadata: Dict[str, Any]


# =====================================================
# PDF EXTRACTION
# =====================================================
def extract_text_pages(pdf_path: Path) -> Dict[int, str]:
    pages = {}
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            pages[i + 1] = text.strip() if text else ""
    return pages


def extract_tables(pdf_path: Path) -> Dict[int, List[str]]:
    result: Dict[int, List[str]] = {}

    try:
        tables = camelot.read_pdf(
            str(pdf_path),
            pages="all",
            flavor="lattice"
        )
    except Exception:
        return result

    for table in tables:
        page = int(table.page)
        rows = table.df.fillna("").astype(str).values.tolist()

        lines = []
        for r in rows:
            row = " | ".join(x.strip() for x in r if x.strip())
            if row:
                lines.append("- " + row)

        if lines:
            result.setdefault(page, []).append(
                "TABEL:\n" + "\n".join(lines)
            )

    return result


def extract_ocr_pages(pdf_path: Path) -> Dict[int, str]:
    images = convert_from_path(pdf_path, dpi=300)
    result = {}

    for i, img in enumerate(images):
        text = pytesseract.image_to_string(
            img,
            lang="ind",
            config="--psm 6"
        )
        result[i + 1] = text.strip()

    return result


# =====================================================
# MERGE (ANTI DATA HILANG)
# =====================================================
def merge_pdf_content(
    text_pages: Dict[int, str],
    table_pages: Dict[int, List[str]],
    ocr_pages: Dict[int, str]
) -> str:
    merged = []

    for page in sorted(text_pages.keys()):
        content = text_pages.get(page, "")

        if page in table_pages:
            content += "\n\n" + "\n".join(table_pages[page])

        if not content.strip():
            content = ocr_pages.get(page, "")

        if content.strip():
            merged.append(content)

    return "\n\n".join(merged)


# =====================================================
# CLEANING
# =====================================================
def preprocess_text(text: str) -> str:
    text = re.sub(r'[│├┤┼┬┴┌┐└┘═─]+', '', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'\s{2,}', ' ', text)
    text = re.sub(r'Rp\.?\s*([0-9])', r'Rp \1', text)
    return text.strip()


# =====================================================
# METADATA & PASAL
# =====================================================
def extract_document_metadata(text: str, filename: str) -> DocumentMetadata:
    lines = text.split("\n")[:50]

    title = "Unknown Document"
    doc_number = None
    doc_type = "SKD"

    for i, line in enumerate(lines):
        if "NOMOR" in line.upper():
            m = re.search(r'\d+\/[A-Za-z]+\/[A-Za-z]+\/\d+', line)
            if m:
                doc_number = m.group(0)

        if "TENTANG" in line.upper() and i + 1 < len(lines):
            title = lines[i + 1]
            if "PERJALANAN DINAS" in title.upper():
                doc_type = "SKD - Perjalanan Dinas"
            elif "LEMBUR" in title.upper():
                doc_type = "SKD - Kerja Lembur"

    return DocumentMetadata(
        filename=filename,
        document_type=doc_type,
        document_number=doc_number,
        title=title,
        date_extracted=datetime.now().isoformat(),
        total_sections=len(re.findall(r'Pasal\s+\d+', text)),
        total_paragraphs=len([l for l in text.split("\n") if len(l) > 20]),
        word_count=len(text.split()),
        has_tables="TABEL:" in text
    )


def extract_sections(text: str) -> List[DocumentSection]:
    sections = []
    splits = re.split(r'(Pasal\s+(\d+))', text)

    for i in range(1, len(splits) - 2, 3):
        title = splits[i]
        number = splits[i + 1]
        content = splits[i + 2]

        sections.append(DocumentSection(
            section_id=f"pasal_{number}",
            section_title=title,
            section_number=number,
            content=content.strip(),
            subsections=re.findall(r'^\d+\.', content, re.MULTILINE),
            word_count=len(content.split())
        ))

    return sections


# =====================================================
# CHUNKING
# =====================================================
def sliding_window_chunk(text: str) -> List[str]:
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        part = text[start:end].strip()
        if part:
            chunks.append(part)
        start = max(end - OVERLAP, end)

    return chunks


def smart_chunk_document(text: str, metadata: DocumentMetadata) -> List[TextChunk]:
    chunks: List[TextChunk] = []
    sections = extract_sections(text)

    if sections:
        for sec in sections:
            base = f"{sec.section_title}\n\n{sec.content}"
            for i, part in enumerate(sliding_window_chunk(base)):
                chunks.append(TextChunk(
                    chunk_id=f"{metadata.filename}_{sec.section_id}_{i+1}",
                    document_filename=metadata.filename,
                    document_type=metadata.document_type,
                    document_title=metadata.title,
                    section_reference=sec.section_title,
                    content=part,
                    word_count=len(part.split()),
                    char_count=len(part),
                    metadata={"section": sec.section_id}
                ))
    else:
        for i, part in enumerate(sliding_window_chunk(text)):
            chunks.append(TextChunk(
                chunk_id=f"{metadata.filename}_chunk_{i+1}",
                document_filename=metadata.filename,
                document_type=metadata.document_type,
                document_title=metadata.title,
                section_reference=None,
                content=part,
                word_count=len(part.split()),
                char_count=len(part),
                metadata={}
            ))

    return chunks


# =====================================================
# MAIN PIPELINE
# =====================================================
def extract_all_pdfs():
    pdf_files = [
        p for p in DATA_DIR.iterdir()
        if p.is_file() and p.suffix.lower() == ".pdf"
    ]

    if not pdf_files:
        raise RuntimeError("❌ Tidak ada PDF di data/raw")

    print(f"📄 Found {len(pdf_files)} PDF(s):")
    for p in pdf_files:
        print(" -", p.name)

    all_docs = []
    all_chunks = []

    for pdf in pdf_files:
        print(f"🔍 Processing {pdf.name}")

        text_pages = extract_text_pages(pdf)
        table_pages = extract_tables(pdf)
        ocr_pages = extract_ocr_pages(pdf)

        merged = merge_pdf_content(text_pages, table_pages, ocr_pages)
        cleaned = preprocess_text(merged)

        metadata = extract_document_metadata(cleaned, pdf.name)
        sections = extract_sections(cleaned)
        chunks = smart_chunk_document(cleaned, metadata)

        all_docs.append({
            "metadata": asdict(metadata),
            "sections": [asdict(s) for s in sections],
            "full_text": cleaned,
            "chunks": [asdict(c) for c in chunks]
        })

        all_chunks.extend(chunks)
        gc.collect()

    return all_docs, all_chunks


def save_outputs(documents, chunks):
    with open(RAW_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(
            {
                "extraction_date": datetime.now().isoformat(),
                "documents": documents,
                "total_documents": len(documents),
                "total_chunks": len(chunks)
            },
            f,
            ensure_ascii=False,
            indent=2
        )

    with open(CHUNKS_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(
            {"chunks": [asdict(c) for c in chunks]},
            f,
            ensure_ascii=False,
            indent=2
        )

    with open(MARKDOWN_OUTPUT, "w", encoding="utf-8") as f:
        f.write("# EXTRACTED SKD DOCUMENTS\n\n")
        for d in documents:
            m = d["metadata"]
            f.write(f"## {m['title']}\n")
            f.write(f"- File: {m['filename']}\n")
            f.write(f"- Type: {m['document_type']}\n")
            f.write(f"- Words: {m['word_count']}\n\n")


def main():
    documents, chunks = extract_all_pdfs()
    save_outputs(documents, chunks)
    print("✅ PDF SKD extraction completed successfully.")


if __name__ == "__main__":
    main()
