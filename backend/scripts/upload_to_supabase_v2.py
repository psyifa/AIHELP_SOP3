"""
SUPABASE UPLOADER - SOP Chatbot
Upload extracted SOP documents ke Supabase dengan auto-clear dan validasi
Terintegrasi dengan extract_sop_complete.py

Requirements:
pip install supabase python-dotenv sentence-transformers

Environment Variables (.env):
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
VECTOR_STORE_TABLE=sop_documents
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

Usage:
python upload_to_supabase.py [--processed-dir ./extracted_sop]
"""

import sys
import json
import time
import os
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional

# Check dependencies
try:
    from dotenv import load_dotenv
    from supabase import create_client, Client
except ImportError:
    print("\n❌ Required packages not installed!")
    print("\nInstall them with:")
    print("  pip install supabase python-dotenv")
    sys.exit(1)

# Load environment
load_dotenv()

# =====================================================
# CONFIGURATION
# =====================================================

# Supabase settings
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
TABLE_NAME = os.getenv("VECTOR_STORE_TABLE", "sop_documents")

# Embedding settings
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIMENSION", "384"))

# Upload settings
BATCH_SIZE = 50
RATE_LIMIT_DELAY = 0.1
CHUNK_SIZE = 1000  # Characters per chunk
CHUNK_OVERLAP = 200

# =====================================================
# TEXT CHUNKER
# =====================================================

class TextChunker:
    """Split long documents into smaller chunks"""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_text(self, text: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Split text into overlapping chunks
        
        Returns:
            List of chunks with metadata
        """
        if not text or len(text) < self.chunk_size:
            return [{
                "content": text,
                "metadata": {**metadata, "chunk_index": 0, "total_chunks": 1}
            }]
        
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence end
                last_period = text.rfind('.', start, end)
                last_newline = text.rfind('\n', start, end)
                break_point = max(last_period, last_newline)
                
                if break_point > start:
                    end = break_point + 1
            
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunks.append({
                    "content": chunk_text,
                    "metadata": {
                        **metadata,
                        "chunk_index": chunk_index,
                        "start_pos": start,
                        "end_pos": end
                    }
                })
                chunk_index += 1
            
            start = end - self.overlap
        
        # Update total_chunks in all metadata
        for chunk in chunks:
            chunk["metadata"]["total_chunks"] = len(chunks)
        
        return chunks

# =====================================================
# EMBEDDER
# =====================================================

class SimpleEmbedder:
    """Generate embeddings for text chunks"""
    
    def __init__(self, model_name: str = EMBEDDING_MODEL):
        self.model_name = model_name
        self.model = None
        self.dimension = EMBEDDING_DIM
        
        print(f"Loading embedding model: {model_name}")
        
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
            self.dimension = self.model.get_sentence_embedding_dimension()
            print(f"✓ Model loaded (dimension: {self.dimension})")
        except ImportError:
            print("\n⚠️  sentence-transformers not installed")
            print("Install with: pip install sentence-transformers")
            print("\nContinuing with dummy embeddings (for testing only)")
            self.model = None
        except Exception as e:
            print(f"⚠️  Could not load model: {e}")
            print("Continuing with dummy embeddings (for testing only)")
            self.model = None
    
    def embed(self, text: str) -> List[float]:
        """Generate embedding for text"""
        if self.model:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        else:
            # Dummy embedding for testing
            import random
            return [random.random() for _ in range(self.dimension)]
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        if self.model:
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            return embeddings.tolist()
        else:
            return [self.embed(text) for text in texts]

# =====================================================
# SUPABASE UPLOADER
# =====================================================

class SupabaseSOPUploader:
    """
    Upload SOP documents ke Supabase vector store
    Designed for extracted SOP documents from extract_sop_complete.py
    """
    
    def __init__(self, processed_dir: str = "./extracted_sop"):
        print("\n" + "="*80)
        print("SUPABASE UPLOADER - SOP Chatbot")
        print("="*80)
        
        self.processed_dir = Path(processed_dir)
        
        # Validate credentials
        if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
            raise ValueError(
                "Missing Supabase credentials!\n"
                "Please set in .env file:\n"
                "  SUPABASE_URL=https://nnpawfzmdacgtjvqmgra.supabase.co\n"
                "  SUPABASE_SERVICE_ROLE_KEY=SUPABASE_SERVICE_ROLE_KEY"
            )
        
        # Initialize Supabase client
        try:
            self.client: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
            print("✓ Connected to Supabase")
        except Exception as e:
            print(f"✗ Failed to connect to Supabase: {e}")
            raise
        
        self.table = TABLE_NAME
        
        # Initialize chunker and embedder
        self.chunker = TextChunker(CHUNK_SIZE, CHUNK_OVERLAP)
        self.embedder = SimpleEmbedder(EMBEDDING_MODEL)
        
        print(f"\nConfiguration:")
        print(f"  • Supabase URL: {SUPABASE_URL}")
        print(f"  • Table: {self.table}")
        print(f"  • Embedding model: {EMBEDDING_MODEL}")
        print(f"  • Embedding dimension: {self.embedder.dimension}")
        print(f"  • Chunk size: {CHUNK_SIZE} chars")
        print(f"  • Chunk overlap: {CHUNK_OVERLAP} chars")
        print(f"  • Processed directory: {self.processed_dir.absolute()}")
    
    def clear_existing_data(self, confirm: bool = True) -> bool:
        """Clear existing data from Supabase table"""
        print("\n" + "-"*80)
        print("🗑️  Checking existing data in Supabase")
        print("-"*80)
        
        try:
            # Get current count
            result = self.client.table(self.table).select("id", count="exact").execute()
            current_count = result.count or 0
            
            if current_count == 0:
                print("✓ Table is empty, ready for fresh upload")
                return True
            
            print(f"⚠️  Found {current_count:,} existing records")
            
            if confirm:
                print(f"\n{'='*80}")
                print(f"⚠️  WARNING: About to DELETE {current_count:,} records!")
                print(f"{'='*80}")
                response = input("\nType 'YES' to confirm deletion: ").strip()
                
                if response != "YES":
                    print("❌ Deletion cancelled by user")
                    return False
            
            # Delete using neq (not equal to impossible value)
            print("Deleting all records...")
            self.client.table(self.table).delete().neq('id', -999999999).execute()
            
            # Verify deletion
            time.sleep(1)
            verify_result = self.client.table(self.table).select("id", count="exact").execute()
            remaining = verify_result.count or 0
            
            if remaining == 0:
                print(f"✅ Successfully deleted all records")
                return True
            else:
                print(f"⚠️  {remaining:,} records still remain")
                if confirm:
                    response = input("Continue anyway? (y/n): ").strip().lower()
                    return response == 'y'
                return True
                
        except Exception as e:
            print(f"Error during deletion: {e}")
            if confirm:
                response = input("Continue anyway? (y/n): ").strip().lower()
                return response == 'y'
            return False
    
    def process_extracted_document(self, json_path: Path) -> List[Dict[str, Any]]:
        """
        Process extracted SOP document into chunks with embeddings
        
        Args:
            json_path: Path to extracted JSON file (from extract_sop_complete.py)
        
        Returns:
            List of chunks ready for upload
        """
        print(f"\n📄 Processing: {json_path.name}")
        
        # Load extracted data
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            print(f"✗ Failed to load {json_path.name}: {e}")
            return []
        
        # Extract information
        raw_text = data.get("raw_text", "")
        structured = data.get("structured_content", {})
        metadata_base = data.get("metadata", {})
        
        if not raw_text:
            print(f"⚠️  No text found in {json_path.name}")
            return []
        
        print(f"  • Text length: {len(raw_text):,} characters")
        print(f"  • Document type: {structured.get('document_type', 'Unknown')}")
        
        # Prepare base metadata
        base_metadata = {
            "source": json_path.stem,
            "document_type": structured.get("document_type", "Unknown"),
            "filename": metadata_base.get("filename", json_path.name),
            "extraction_date": metadata_base.get("extraction_date", ""),
            "sections": len(structured.get("sections", [])),
            "definitions": len(structured.get("definitions", {}))
        }
        
        # Add key data if available
        if structured.get("key_data"):
            base_metadata["key_data"] = structured["key_data"]
        
        # Chunk the text
        print(f"  • Creating chunks...")
        chunks = self.chunker.chunk_text(raw_text, base_metadata)
        print(f"  • Created {len(chunks)} chunks")
        
        # Generate embeddings
        print(f"  • Generating embeddings...")
        texts = [chunk["content"] for chunk in chunks]
        embeddings = self.embedder.embed_batch(texts)
        
        # Combine chunks with embeddings
        for chunk, embedding in zip(chunks, embeddings):
            chunk["embedding"] = embedding
        
        print(f"  ✓ Processed {len(chunks)} chunks with embeddings")
        
        return chunks
    
    def upload_chunks(self, chunks: List[Dict[str, Any]], source_name: str) -> Dict[str, Any]:
        """Upload chunks to Supabase in batches"""
        if not chunks:
            return {"status": "error", "error": "No chunks to upload"}
        
        print(f"\n📤 Uploading {len(chunks)} chunks from {source_name}")
        
        # Prepare records
        records = []
        for chunk in chunks:
            record = {
                "content": chunk["content"],
                "embedding": chunk["embedding"],
                "metadata": chunk["metadata"]
            }
            records.append(record)
        
        # Upload in batches
        total_uploaded = 0
        total_batches = (len(records) + BATCH_SIZE - 1) // BATCH_SIZE
        failed_batches = []
        
        for i in range(0, len(records), BATCH_SIZE):
            batch = records[i:i+BATCH_SIZE]
            batch_num = (i // BATCH_SIZE) + 1
            
            try:
                self.client.table(self.table).insert(batch).execute()
                total_uploaded += len(batch)
                
                progress = (total_uploaded / len(records)) * 100
                print(f"  ✓ Batch {batch_num}/{total_batches}: {total_uploaded}/{len(records)} ({progress:.1f}%)")
                
                time.sleep(RATE_LIMIT_DELAY)
                
            except Exception as e:
                print(f"  ✗ Batch {batch_num} failed: {e}")
                failed_batches.append(batch_num)
        
        if failed_batches:
            print(f"  ⚠️  {len(failed_batches)} batch(es) failed")
        
        return {
            "status": "success" if total_uploaded > 0 else "error",
            "total": len(records),
            "uploaded": total_uploaded,
            "failed_batches": len(failed_batches)
        }
    
    def upload_all(self, clear_first: bool = True) -> bool:
        """Upload all extracted SOP documents"""
        # Find JSON files
        json_files = [
            f for f in self.processed_dir.glob("*.json")
            if not f.name.startswith("all_") and f.name.endswith("_extracted.json") or 
               f.stem.startswith("SKD_")
        ]
        
        # Also check for _structured.json files
        if not json_files:
            json_files = list(self.processed_dir.glob("*extracted.json"))
        
        if not json_files:
            print(f"\n❌ No extracted JSON files found in {self.processed_dir}")
            print("\n💡 Run extraction first:")
            print("   python extract_sop_complete.py <pdf_files> -o extracted_sop")
            return False
        
        print(f"\n📁 Found {len(json_files)} extracted document(s):")
        for f in json_files:
            size_kb = f.stat().st_size / 1024
            print(f"   • {f.name} ({size_kb:.1f} KB)")
        
        # Clear existing data
        if clear_first:
            if not self.clear_existing_data(confirm=True):
                print("Upload cancelled")
                return False
        
        # Process and upload each document
        print("\n" + "="*80)
        print("📤 UPLOAD PROCESS")
        print("="*80)
        
        all_results = []
        total_chunks_uploaded = 0
        
        for idx, json_file in enumerate(json_files, 1):
            print(f"\n[{idx}/{len(json_files)}]")
            
            # Process document into chunks
            chunks = self.process_extracted_document(json_file)
            
            if not chunks:
                print(f"⚠️  Skipping {json_file.name} (no chunks generated)")
                continue
            
            # Upload chunks
            result = self.upload_chunks(chunks, json_file.stem)
            result["file"] = json_file.name
            result["chunks_generated"] = len(chunks)
            all_results.append(result)
            
            if result["status"] == "success":
                total_chunks_uploaded += result["uploaded"]
        
        # Summary
        print("\n" + "="*80)
        print("📊 UPLOAD SUMMARY")
        print("="*80)
        
        success_count = sum(1 for r in all_results if r["status"] == "success")
        
        for result in all_results:
            if result["status"] == "success":
                print(f"\n✅ {result['file']}")
                print(f"   Chunks generated: {result['chunks_generated']}")
                print(f"   Uploaded: {result['uploaded']}")
                if result['failed_batches'] > 0:
                    print(f"   Failed batches: {result['failed_batches']}")
            else:
                print(f"\n❌ {result['file']}")
                print(f"   Error: {result.get('error', 'Unknown error')}")
        
        print(f"\n{'='*80}")
        print(f"Files processed: {success_count}/{len(json_files)}")
        print(f"Total chunks uploaded: {total_chunks_uploaded:,}")
        print(f"{'='*80}")
        
        return success_count > 0 and total_chunks_uploaded > 0
    
    def verify_upload(self) -> bool:
        """Verify upload by checking database contents"""
        print("\n" + "="*80)
        print("🔍 VERIFICATION")
        print("="*80)
        
        try:
            # Get count
            result = self.client.table(self.table).select("metadata", count="exact").execute()
            total_count = result.count or 0
            
            if total_count == 0:
                print("❌ No records found in database!")
                return False
            
            print(f"✅ Database contains {total_count:,} chunks")
            
            # Count by source
            sources = {}
            if result.data:
                for item in result.data:
                    source = item.get("metadata", {}).get("source", "Unknown")
                    sources[source] = sources.get(source, 0) + 1
            
            if sources:
                print(f"\n📄 Documents ({len(sources)}):")
                for source, count in sorted(sources.items()):
                    print(f"   • {source}: {count:,} chunks")
            
            # Sample records
            print("\n📊 Sample records:")
            sample_result = self.client.table(self.table).select("content, metadata").limit(3).execute()
            
            if sample_result.data:
                for i, record in enumerate(sample_result.data, 1):
                    content = record.get("content", "")
                    metadata = record.get("metadata", {})
                    
                    print(f"\n   Sample {i}:")
                    print(f"     Source: {metadata.get('source', 'N/A')}")
                    print(f"     Document type: {metadata.get('document_type', 'N/A')}")
                    print(f"     Chunk: {metadata.get('chunk_index', 0)}/{metadata.get('total_chunks', 0)}")
                    print(f"     Content: {content[:100]}...")
            
            print("\n✅ Verification complete!")
            return True
            
        except Exception as e:
            print(f"Verification failed: {e}")
            return False

# =====================================================
# MAIN
# =====================================================

def main():
    parser = argparse.ArgumentParser(description='Upload extracted SOP documents to Supabase')
    parser.add_argument('--processed-dir', default='./extracted_sop',
                       help='Directory containing extracted JSON files')
    parser.add_argument('--no-clear', action='store_true',
                       help='Do not clear existing data before upload')
    parser.add_argument('--no-confirm', action='store_true',
                       help='Skip confirmation prompts')
    
    args = parser.parse_args()
    
    print("\n" + "="*80)
    print("📤 SUPABASE UPLOADER - SOP Chatbot")
    print("="*80)
    print("\nThis tool will:")
    print("  1. Load extracted SOP documents (JSON files)")
    print("  2. Split into chunks with overlap")
    print("  3. Generate embeddings for each chunk")
    print("  4. Upload to Supabase vector store")
    print("  5. Verify upload success")
    print("="*80)
    
    # Check credentials
    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        print("\n❌ Supabase credentials missing!")
        print("\nRequired in .env file:")
        print("  • SUPABASE_URL")
        print("  • SUPABASE_SERVICE_ROLE_KEY")
        print("  • VECTOR_STORE_COLLECTION (optional, default: sop_documents)")
        print("  • EMBEDDING_DIMENSION (optional, default: 384)")
        return 1
    
    # Check processed directory
    processed_dir = Path(args.processed_dir)
    if not processed_dir.exists():
        print(f"\n❌ Processed directory not found: {processed_dir}")
        print("\n💡 Run extraction first:")
        print("   python extract_sop_complete.py <pdf_files> -o extracted_sop")
        return 1
    
    try:
        # Initialize uploader
        uploader = SupabaseSOPUploader(args.processed_dir)
        
        # Upload
        success = uploader.upload_all(clear_first=not args.no_clear)
        
        # Verify
        if success:
            uploader.verify_upload()
        
        # Final message
        print("\n" + "="*80)
        if success:
            print("✅ UPLOAD SUCCESSFUL!")
            print("="*80)
            print("\n🎉 Your SOP documents are now in Supabase!")
            print("\n📋 Next steps:")
            print("  1. Test semantic search in your chatbot")
            print("  2. Try sample queries")
            print("  3. Monitor query performance")
        else:
            print("❌ UPLOAD FAILED")
            print("="*80)
            print("\n💡 Troubleshooting:")
            print("  • Verify Supabase credentials in .env")
            print("  • Ensure table exists in Supabase")
            print("  • Check network connection")
            print("  • Run extraction if no JSON files found")
        print("="*80 + "\n")
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Upload cancelled by user")
        return 1
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())