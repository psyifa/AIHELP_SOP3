"""
VERIFICATION SCRIPT
Verifikasi kualitas hasil ekstraksi PDF sebelum upload ke Supabase

Usage:
python scripts/verify_extraction.py
"""

import json
from pathlib import Path
from typing import Dict, List, Any
from collections import Counter

from loguru import logger

# =====================================================
# CONFIGURATION
# =====================================================

DATA_DIR = Path("data/processed")
EXPECTED_EMBEDDING_DIM = 384  # all-MiniLM-L6-v2 dimension

# =====================================================
# VERIFIER CLASS
# =====================================================

class ExtractionVerifier:
    """Verify quality of extracted chunks"""
    
    def __init__(self):
        self.files = list(DATA_DIR.glob("*.json"))
        self.issues = []
    
    def verify_all(self):
        """Run all verification checks"""
        print("\n" + "="*70)
        print("🔍 EXTRACTION VERIFICATION")
        print("="*70)
        
        if not self.files:
            print(f"\n❌ No JSON files found in {DATA_DIR}")
            print("💡 Run extraction first: python scripts/extract_pdf.py")
            return False
        
        print(f"\n📁 Found {len(self.files)} file(s) to verify")
        print()
        
        all_valid = True
        total_chunks = 0
        total_chars = 0
        
        for idx, json_file in enumerate(self.files, 1):
            print(f"[{idx}/{len(self.files)}] Checking: {json_file.name}")
            
            result = self.verify_file(json_file)
            
            if result['valid']:
                print(f"  ✅ VALID")
                print(f"     Chunks: {result['chunk_count']}")
                print(f"     Characters: {result['total_chars']:,}")
                print(f"     Avg chunk size: {result['avg_chunk_size']:.0f} chars")
                
                total_chunks += result['chunk_count']
                total_chars += result['total_chars']
                
                if result['warnings']:
                    print(f"  ⚠️  {len(result['warnings'])} warning(s):")
                    for warning in result['warnings'][:3]:
                        print(f"     • {warning}")
            else:
                print(f"  ❌ INVALID")
                print(f"     Errors: {len(result['errors'])}")
                for error in result['errors'][:5]:
                    print(f"     • {error}")
                all_valid = False
            
            print()
        
        # Summary
        print("="*70)
        print("📊 SUMMARY")
        print("="*70)
        print(f"Files checked: {len(self.files)}")
        print(f"Total chunks: {total_chunks:,}")
        print(f"Total characters: {total_chars:,}")
        
        if total_chunks > 0:
            print(f"Average chunk size: {total_chars / total_chunks:.0f} chars")
        
        print("="*70)
        
        if all_valid:
            print("\n✅ ALL FILES VALID!")
            print("\n📋 Ready for upload:")
            print("   python scripts/upload_to_supabase.py")
        else:
            print("\n❌ SOME FILES INVALID!")
            print("\n💡 Please fix the errors above before uploading")
        
        print()
        
        return all_valid
    
    def verify_file(self, json_path: Path) -> Dict[str, Any]:
        """Verify single JSON file"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'chunk_count': 0,
            'total_chars': 0,
            'avg_chunk_size': 0
        }
        
        try:
            # Load JSON
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if not isinstance(data, list):
                result['valid'] = False
                result['errors'].append("Data must be a list")
                return result
            
            if not data:
                result['valid'] = False
                result['errors'].append("File is empty")
                return result
            
            result['chunk_count'] = len(data)
            
            # Check each chunk
            chunk_sizes = []
            
            for idx, chunk in enumerate(data):
                # Check required fields
                if 'content' not in chunk:
                    result['errors'].append(f"Chunk {idx}: missing 'content'")
                    result['valid'] = False
                    continue
                
                if 'embedding' not in chunk:
                    result['errors'].append(f"Chunk {idx}: missing 'embedding'")
                    result['valid'] = False
                    continue
                
                # Check content
                content = chunk['content']
                if not isinstance(content, str):
                    result['errors'].append(f"Chunk {idx}: content not string")
                    result['valid'] = False
                    continue
                
                if not content.strip():
                    result['errors'].append(f"Chunk {idx}: content is empty")
                    result['valid'] = False
                    continue
                
                chunk_size = len(content)
                chunk_sizes.append(chunk_size)
                result['total_chars'] += chunk_size
                
                # Warnings for unusual sizes
                if chunk_size < 50:
                    result['warnings'].append(f"Chunk {idx}: very short ({chunk_size} chars)")
                elif chunk_size > 2000:
                    result['warnings'].append(f"Chunk {idx}: very long ({chunk_size} chars)")
                
                # Check embedding
                embedding = chunk['embedding']
                
                if not isinstance(embedding, list):
                    result['errors'].append(f"Chunk {idx}: embedding not list")
                    result['valid'] = False
                    continue
                
                if len(embedding) != EXPECTED_EMBEDDING_DIM:
                    result['errors'].append(
                        f"Chunk {idx}: wrong embedding dim ({len(embedding)} != {EXPECTED_EMBEDDING_DIM})"
                    )
                    result['valid'] = False
                    continue
                
                if not all(isinstance(x, (int, float)) for x in embedding):
                    result['errors'].append(f"Chunk {idx}: embedding has non-numeric values")
                    result['valid'] = False
                    continue
            
            # Calculate average
            if chunk_sizes:
                result['avg_chunk_size'] = sum(chunk_sizes) / len(chunk_sizes)
            
        except json.JSONDecodeError as e:
            result['valid'] = False
            result['errors'].append(f"Invalid JSON: {e}")
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Error: {e}")
        
        return result
    
    def show_sample_content(self, num_samples: int = 3):
        """Show sample chunks from files"""
        print("\n" + "="*70)
        print(f"📄 SAMPLE CONTENT (first {num_samples} chunks)")
        print("="*70)
        
        for json_file in self.files[:2]:  # Max 2 files
            print(f"\n📁 File: {json_file.name}")
            print("-"*70)
            
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                for i, chunk in enumerate(data[:num_samples]):
                    content = chunk.get('content', '')
                    metadata = chunk.get('metadata', {})
                    
                    print(f"\n  Chunk {i}:")
                    print(f"    Length: {len(content)} chars")
                    
                    if metadata:
                        print(f"    Metadata:")
                        for key, value in metadata.items():
                            if key not in ['embedding']:
                                print(f"      • {key}: {value}")
                    
                    print(f"    Content preview:")
                    preview = content[:300].replace('\n', '\n      ')
                    print(f"      {preview}...")
            
            except Exception as e:
                print(f"  Error reading file: {e}")
        
        print("\n" + "="*70)


# =====================================================
# MAIN
# =====================================================

def main():
    """Main entry point"""
    print("\n" + "🔍"*35)
    print("Extraction Quality Verification")
    print("🔍"*35)
    
    # Check data directory
    if not DATA_DIR.exists():
        print(f"\n❌ Directory not found: {DATA_DIR}")
        print("\n💡 Run extraction first:")
        print("   python scripts/extract_pdf.py")
        return 1
    
    verifier = ExtractionVerifier()
    
    # Run verification
    all_valid = verifier.verify_all()
    
    # Show samples
    if all_valid:
        response = input("\n📄 Show sample content? (y/n): ")
        if response.lower() == 'y':
            verifier.show_sample_content()
    
    return 0 if all_valid else 1


if __name__ == "__main__":
    exit(main())