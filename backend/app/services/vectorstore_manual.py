from langchain_community.vectorstores import SupabaseVectorStore
from langchain_community.embeddings import HuggingFaceEmbeddings
from supabase import create_client
from app.core.config import settings


def get_vectorstore():
    embedding = HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL
    )

    supabase = create_client(
        settings.SUPABASE_URL,
        settings.SUPABASE_SERVICE_ROLE_KEY
    )

    vectorstore = SupabaseVectorStore(
        client=supabase,
        embedding=embedding,
        table_name=settings.VECTOR_STORE_COLLECTION,
        query_name="match_documents",  # default
    )

    return vectorstore
