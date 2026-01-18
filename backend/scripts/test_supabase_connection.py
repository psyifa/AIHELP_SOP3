"""
Test Supabase Connection
Script untuk verify koneksi ke Supabase dan setup database
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client, Client

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Load environment
load_dotenv()


def test_connection():
    """Test basic connection to Supabase"""
    print("\n" + "=" * 60)
    print("Testing Supabase Connection")
    print("=" * 60 + "\n")
    
    # Get credentials from environment
    supabase_url = os.getenv('SUPABASE_URL')
    supabase_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY') or os.getenv('SUPABASE_KEY')
    
    print("Configuration:")
    print(f"  URL: {supabase_url}")
    print(f"  Key: {supabase_key[:20]}..." if supabase_key else "  Key: NOT FOUND")
    print()
    
    if not supabase_url or not supabase_key:
        print("❌ Error: Missing Supabase credentials!")
        print("Please check your .env file")
        return False
    
    try:
        # Create client
        print("Connecting to Supabase...")
        supabase: Client = create_client(supabase_url, supabase_key)
        print("✓ Client created successfully")
        
        # Test connection by checking if pgvector extension exists
        print("\nChecking pgvector extension...")
        try:
            # Try to select from pg_extension
            result = supabase.rpc('pg_extension', {}).execute()
            print("✓ Can execute RPC calls")
        except Exception as e:
            print(f"⚠️  Note: {e}")
            print("This is OK - we'll verify table access instead")
        
        # Check if sop_documents table exists
        print("\nChecking sop_documents table...")
        try:
            result = supabase.table('sop_documents').select("count", count="exact").limit(0).execute()
            count = result.count or 0
            print(f"✓ Table 'sop_documents' exists")
            print(f"  Current row count: {count}")
        except Exception as e:
            print(f"⚠️  Table 'sop_documents' not found: {e}")
            print("\n📝 Action required:")
            print("   1. Go to Supabase Dashboard")
            print("   2. Open SQL Editor")
            print("   3. Run the SQL in 'supabase_setup.sql'")
            return False
        
        # Try to insert and delete a test record
        print("\nTesting write permissions...")
        try:
            # Insert test record
            test_data = {
                'chunk_id': 0,
                'content': 'TEST - Please ignore',
                'metadata': {'source': 'connection_test.txt', 'test': True},
                'embedding': [0.0] * 384  # 384 dimensions for all-MiniLM-L6-v2
            }
            
            insert_result = supabase.table('sop_documents').insert(test_data).execute()
            
            if insert_result.data:
                test_id = insert_result.data[0]['id']
                print(f"✓ Write permission OK (test ID: {test_id})")
                
                # Delete test record
                supabase.table('sop_documents').delete().eq('id', test_id).execute()
                print("✓ Delete permission OK")
            
        except Exception as e:
            print(f"⚠️  Write test failed: {e}")
            print("This might be OK if table structure is different")
        
        # Get table statistics
        print("\nDatabase Statistics:")
        try:
            # Count total documents
            result = supabase.table('sop_documents').select('metadata', count='exact').execute()
            total_chunks = result.count or 0
            
            # Count unique sources
            if result.data:
                sources = set()
                for item in result.data:
                    if item.get('metadata') and item['metadata'].get('source'):
                        sources.add(item['metadata']['source'])
                
                print(f"  Total documents: {len(sources)}")
                print(f"  Total chunks: {total_chunks}")
                
                if sources:
                    print("\n  Documents in database:")
                    for i, source in enumerate(sources, 1):
                        print(f"    {i}. {source}")
            else:
                print("  Total documents: 0")
                print("  Total chunks: 0")
                print("\n  📄 Database is empty - ready for document upload!")
                
        except Exception as e:
            print(f"  Could not get statistics: {e}")
        
        print("\n" + "=" * 60)
        print("✅ Supabase Connection Test: SUCCESS")
        print("=" * 60)
        return True
        
    except Exception as e:
        print("\n" + "=" * 60)
        print(f"❌ Supabase Connection Test: FAILED")
        print("=" * 60)
        print(f"\nError: {e}")
        print("\nTroubleshooting:")
        print("  1. Verify SUPABASE_URL is correct")
        print("  2. Verify SUPABASE_SERVICE_ROLE_KEY is correct")
        print("  3. Check if project is active in Supabase dashboard")
        print("  4. Check internet connection")
        return False


def test_embedding_dimension():
    """Test if embedding dimension matches model"""
    print("\n" + "=" * 60)
    print("Testing Embedding Model")
    print("=" * 60 + "\n")
    
    try:
        from sentence_transformers import SentenceTransformer
        
        model_name = os.getenv('EMBEDDING_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')
        print(f"Loading model: {model_name}")
        
        model = SentenceTransformer(model_name)
        
        # Test encode
        test_text = "Test embedding generation"
        embedding = model.encode([test_text])[0]
        
        dimension = len(embedding)
        expected_dimension = int(os.getenv('EMBEDDING_DIMENSION', 384))
        
        print(f"✓ Model loaded successfully")
        print(f"  Actual dimension: {dimension}")
        print(f"  Expected dimension: {expected_dimension}")
        
        if dimension == expected_dimension:
            print("✓ Dimensions match!")
        else:
            print(f"⚠️  Warning: Dimension mismatch!")
            print(f"   Update EMBEDDING_DIMENSION={dimension} in .env")
        
        return True
        
    except Exception as e:
        print(f"❌ Embedding model test failed: {e}")
        print("\nMake sure sentence-transformers is installed:")
        print("  pip install sentence-transformers")
        return False


def main():
    """Run all tests"""
    print("\n" + "🚀" * 30)
    print("Supabase Setup Verification")
    print("🚀" * 30)
    
    # Test connection
    conn_ok = test_connection()
    
    # Test embedding
    if conn_ok:
        embed_ok = test_embedding_dimension()
    
    # Final summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    if conn_ok:
        print("✅ Supabase connection: OK")
        print("✅ Ready to process documents!")
        print("\nNext steps:")
        print("  1. Place DOCX files in backend/data/raw/")
        print("  2. Run: python scripts/process_documents.py")
        print("  3. Run: python scripts/upload_to_supabase.py")
    else:
        print("❌ Supabase connection: FAILED")
        print("\nPlease fix the issues above before proceeding")
    
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()