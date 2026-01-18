# Create file: test_retrieval.py
from supabase import create_client
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import os

load_dotenv()

# Initialize
supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Test query
query = "Apa itu kerja lembur"
embedding = model.encode(query).tolist()

# Search
response = supabase.rpc("match_documents", {
    "query_embedding": embedding,
    "match_count": 5
}).execute()

print(f"Found {len(response.data)} documents")
for i, doc in enumerate(response.data, 1):
    print(f"\n--- Document {i} ---")
    print(f"Distance: {doc['distance']}")
    print(f"Source: {doc['metadata'].get('source')}")
    print(f"Content: {doc['content'][:200]}...")