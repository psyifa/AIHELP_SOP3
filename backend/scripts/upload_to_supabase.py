"""
SUPABASE UPLOADER - SOP CHATBOT (FINAL & FIXED)

Input  : backend/data/processed/skd_chunks.json
Output : Supabase pgvector table

- Auto embedding generation
- Compatible with process_documents_v2.py output
- Batch upload
- Safe validation
"""

import os
import json
import time
import uuid
from pathlib import Path
from typing import List, Dict, Any

from dotenv import load_dotenv
from loguru import logger
from supabase import create_client, Client
from sentence_transformers import SentenceTransformer

# =====================================================
# ENV & LOGGING
# =====================================================
load_dotenv()

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
logger.add(
    LOG_DIR / "upload_supabase.log",
    rotation="10 MB",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
)

# =====================================================
# CONFIG
# =====================================================
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"

CHUNKS_FILE = DATA_DIR / "skd_chunks.json"

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
TABLE_NAME = os.getenv("VECTOR_STORE_COLLECTION", "sop_documents")

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2"
)
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIMENSION", "384"))

BATCH_SIZE = 50
RATE_LIMIT_DELAY = 0.1


# =====================================================
# UPLOADER
# =====================================================
class SupabaseUploader:

    def __init__(self):
        if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
            raise RuntimeError(
                "SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY missing in .env"
            )

        self.client: Client = create_client(
            SUPABASE_URL,
            SUPABASE_SERVICE_KEY
        )
        logger.success("✓ Connected to Supabase")

        self.table = TABLE_NAME
        self.expected_dim = EMBEDDING_DIM

        # Load embedding model
        logger.info(f"Loading embedding model: {EMBEDDING_MODEL}")
        self.embedder = SentenceTransformer(EMBEDDING_MODEL)
        logger.success("✓ Embedding model loaded")

    # -------------------------------------------------
    # CLEAR TABLE
    # -------------------------------------------------
    def clear_table(self):
        logger.warning("🗑️  Clearing existing data...")

        # id adalah bigint → pakai kondisi numerik yang selalu true
        self.client.table(self.table) \
            .delete() \
            .neq("id", "") \
            .execute()

        logger.success("✓ Table cleared")

    # -------------------------------------------------
    # LOAD CHUNKS
    # -------------------------------------------------
    def load_chunks(self) -> List[Dict[str, Any]]:
        if not CHUNKS_FILE.exists():
            raise FileNotFoundError(f"{CHUNKS_FILE} not found")

        with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, dict) or "chunks" not in data:
            raise ValueError("Invalid skd_chunks.json format")

        chunks = data["chunks"]
        logger.info(f"✓ Loaded {len(chunks)} chunks")
        return chunks

    # -------------------------------------------------
    # EMBEDDING + VALIDATION
    # -------------------------------------------------
    def prepare_records(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        records = []

        for idx, chunk in enumerate(chunks):
            content = chunk.get("content", "").strip()
            if not content:
                continue

            # Generate embedding
            embedding = self.embedder.encode(
                content,
                normalize_embeddings=True
            ).tolist()

            if len(embedding) != self.expected_dim:
                logger.error(
                    f"Embedding dim mismatch at chunk {idx}: "
                    f"{len(embedding)} != {self.expected_dim}"
                )
                continue

            # SOP-aware metadata
            metadata = {
                "source": chunk.get("document_filename"),
                "document_type": chunk.get("document_type"),
                "document_title": chunk.get("document_title"),
                "section": chunk.get("section_reference"),
                "chunk_id": chunk.get("chunk_id"),
                "word_count": chunk.get("word_count"),
                "char_count": chunk.get("char_count"),
            }

            record = {
                "id": str(uuid.uuid4()),
                "content": content,
                "embedding": embedding,
                "metadata": metadata,
            }

            records.append(record)

        logger.success(f"✓ Prepared {len(records)} records")
        return records

    # -------------------------------------------------
    # UPLOAD
    # -------------------------------------------------
    def upload(self, records: List[Dict[str, Any]]):
        logger.info("📤 Uploading to Supabase...")

        total = len(records)
        uploaded = 0

        for i in range(0, total, BATCH_SIZE):
            batch = records[i:i + BATCH_SIZE]

            self.client.table(self.table) \
                .insert(batch) \
                .execute()

            uploaded += len(batch)
            progress = uploaded / total * 100

            logger.info(
                f"✓ Uploaded {uploaded}/{total} ({progress:.1f}%)"
            )

            time.sleep(RATE_LIMIT_DELAY)

        logger.success("✅ Upload completed")

    # -------------------------------------------------
    # VERIFY
    # -------------------------------------------------
    def verify(self):
        result = self.client.table(self.table) \
            .select("id", count="exact") \
            .execute()

        count = result.count or 0
        logger.success(f"🔍 Supabase now contains {count} records")


# =====================================================
# MAIN
# =====================================================
def main():
    print("\n" + "=" * 70)
    print("📤 SUPABASE UPLOADER – SOP CHATBOT (FINAL)")
    print("=" * 70)

    uploader = SupabaseUploader()

    chunks = uploader.load_chunks()
    records = uploader.prepare_records(chunks)

    if not records:
        raise RuntimeError("No valid records to upload")

    # Clear table before upload (recommended)
    uploader.clear_table()

    uploader.upload(records)
    uploader.verify()

    print("\n" + "=" * 70)
    print("✅ ALL DONE – SOP chunks are now in Supabase")
    print("=" * 70)


if __name__ == "__main__":
    main()
