"""
RAG Service - ENHANCED
Domain-aware, metadata-aware, robust SOP answering
"""

from typing import Dict, Any, Optional, List
from loguru import logger

from sentence_transformers import SentenceTransformer
from supabase import create_client

from app.core.config import settings
from app.services.prompts import SOP_SYSTEM_PROMPT


# =====================================================
# VECTOR STORE (SUPABASE RPC)
# =====================================================
class ManualSupabaseVectorStore:
    """Vector store menggunakan Supabase RPC function match_documents"""

    def __init__(self):
        logger.info("Initializing Supabase Vector Store...")

        self.supabase = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_ROLE_KEY
        )

        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self.table_name = settings.VECTOR_STORE_COLLECTION

        logger.success("✓ Vector Store initialized")

    def similarity_search(
        self,
        query: str,
        k: int = 5,
    ) -> List[Dict[str, Any]]:
        try:
            embedding = self.model.encode(query).tolist()

            response = self.supabase.rpc(
                "match_documents",
                {
                    "query_embedding": embedding,
                    "match_count": k,
                }
            ).execute()

            return response.data or []

        except Exception as e:
            logger.error(f"Vector search error: {e}")
            return []


# =====================================================
# RAG SERVICE (ENHANCED)
# =====================================================
class RAGService:
    """Enhanced RAG Service untuk SOP Chatbot"""

    def __init__(self):
        logger.info("=" * 70)
        logger.info("Initializing RAG Service (ENHANCED)")
        logger.info("=" * 70)

        self.vectorstore = ManualSupabaseVectorStore()

        from langchain_groq import ChatGroq
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import StrOutputParser

        self.llm = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )

        self.prompt = ChatPromptTemplate.from_template(SOP_SYSTEM_PROMPT)
        self.chain = self.prompt | self.llm | StrOutputParser()

        self.max_distance = 0.45
        self.top_k = settings.SIMILARITY_TOP_K

        logger.success("✓ RAG Service ready")


    # =================================================
    # DOMAIN DETECTION
    # =================================================
    def _detect_domain(self, query: str) -> Optional[str]:
        q = query.lower()

        if "lembur" in q:
            return "lembur"
        if "perjalanan" in q or "dinas" in q:
            return "perjalanan"

        return None


    def _domain_match(self, domain: str, doc: Dict[str, Any]) -> bool:
        doc_type = (doc.get("metadata", {}) or {}).get("document_type", "").lower()
        return domain in doc_type


    # =================================================
    # MAIN QUERY
    # =================================================
    async def query(
        self,
        query: str,
        conversation_id: Optional[str] = None,
        use_context: bool = True,
    ) -> Dict[str, Any]:

        logger.info("=" * 70)
        logger.info(f"QUERY: {query}")
        logger.info("=" * 70)

        domain = self._detect_domain(query)
        logger.info(f"Detected domain: {domain}")

        # 1️⃣ RETRIEVE
        docs = self.vectorstore.similarity_search(query, self.top_k)

        if not docs:
            return self._no_context_response(query, conversation_id)

        # 2️⃣ FILTER + DOMAIN BOOST
        filtered_docs = []
        for doc in docs:
            distance = doc.get("distance", 1.0)

            if distance <= self.max_distance:
                filtered_docs.append(doc)
            elif domain and self._domain_match(domain, doc):
                # DOMAIN OVERRIDE (INI KUNCI)
                filtered_docs.append(doc)

        if not filtered_docs:
            return self._no_context_response(query, conversation_id)

        # 3️⃣ BUILD CONTEXT (METADATA AWARE)
        context_chunks = []

        for i, doc in enumerate(filtered_docs, start=1):
            metadata = doc.get("metadata", {}) or {}
            content = doc.get("content", "")

            chunk = [f"[DOKUMEN {i}]"]

            if metadata.get("document_type"):
                chunk.append(f"Jenis Dokumen: {metadata['document_type']}")

            if metadata.get("section_reference"):
                chunk.append(f"Bagian: {metadata['section_reference']}")

            if metadata.get("source"):
                chunk.append(f"Sumber File: {metadata['source']}")

            chunk.append("")
            chunk.append(content.strip())
            chunk.append("-" * 50)

            context_chunks.append("\n".join(chunk))

        context = "\n\n".join(context_chunks)

        # 4️⃣ LLM
        try:
            answer = await self.chain.ainvoke({
                "context": context,
                "question": query,
            })
        except Exception as e:
            logger.error(f"LLM error: {e}")
            return self._no_context_response(query, conversation_id)

        # 5️⃣ SOURCES
        sources = []
        for doc in filtered_docs:
            metadata = doc.get("metadata", {}) or {}
            sources.append({
                "distance": float(doc.get("distance", 1.0)),
                "metadata": {
                    "source": metadata.get("source"),
                    "document_type": metadata.get("document_type"),
                    "section_reference": metadata.get("section_reference"),
                },
                "content": doc.get("content", "")[:300]
            })

        return {
            "answer": answer,
            "sources": sources,
            "conversation_id": conversation_id,
        }


    # =================================================
    # FALLBACK
    # =================================================
    def _no_context_response(
        self,
        query: str,
        conversation_id: Optional[str]
    ) -> Dict[str, Any]:
        return {
            "answer": (
                "Berdasarkan dokumen SOP yang tersedia, "
                "informasi yang relevan untuk pertanyaan ini "
                "tidak ditemukan secara spesifik."
            ),
            "sources": [],
            "conversation_id": conversation_id,
        }
