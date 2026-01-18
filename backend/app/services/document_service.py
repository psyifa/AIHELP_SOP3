"""
Document Service - Fixed untuk compatibility dengan Supabase functions
"""

from typing import List, Dict, Optional
from sentence_transformers import SentenceTransformer
from supabase import create_client, Client
from loguru import logger
from app.core.config import settings


class DocumentService:
    """Service for document management"""
    
    def __init__(self):
        """Initialize document service"""
        logger.info("Initializing Document Service...")
        
        # Initialize Supabase client
        self.supabase: Client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_ROLE_KEY
        )
        
        # Initialize embedding model for search
        self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
        
        self.table_name = settings.VECTOR_STORE_COLLECTION
        
        logger.success("✓ Document Service initialized")
    
    async def list_documents(self) -> List[Dict]:
        """
        Get list of all documents using Supabase function
        
        Returns:
            List of documents with metadata
        """
        try:
            logger.info("Fetching document list...")
            
            # Use Supabase function list_sources() yang sudah dibuat
            response = self.supabase.rpc("list_sources", {}).execute()
            
            if not response.data:
                logger.warning("No documents found")
                return []
            
            # Format response
            documents = []
            for item in response.data:
                documents.append({
                    "source": item.get("source", "Unknown"),
                    "num_chunks": item.get("chunk_count", 0),
                    "file_size": item.get("total_chars", 0),
                    "created_at": item.get("first_uploaded", "N/A"),
                })
            
            logger.info(f"✓ Found {len(documents)} documents")
            return documents
            
        except Exception as e:
            logger.error(f"Error listing documents: {e}")
            
            # Fallback: query table directly
            try:
                logger.info("Trying fallback method...")
                response = self.supabase.table(self.table_name).select("metadata").execute()
                
                if not response.data:
                    return []
                
                # Group by source manually
                documents_dict = {}
                for item in response.data:
                    metadata = item.get('metadata', {})
                    source = metadata.get('source', 'Unknown')
                    
                    if source not in documents_dict:
                        documents_dict[source] = {
                            'source': source,
                            'num_chunks': 0,
                            'file_size': 0,
                            'created_at': 'N/A'
                        }
                    
                    documents_dict[source]['num_chunks'] += 1
                
                return list(documents_dict.values())
                
            except Exception as fallback_error:
                logger.error(f"Fallback also failed: {fallback_error}")
                raise
    
    async def get_statistics(self) -> Dict:
        """
        Get document statistics using Supabase function
        
        Returns:
            Statistics about stored documents
        """
        try:
            logger.info("Fetching document statistics...")
            
            # Use Supabase function get_document_stats()
            response = self.supabase.rpc("get_document_stats", {}).execute()
            
            if response.data and len(response.data) > 0:
                stats = response.data[0]
                
                result = {
                    'total_documents': int(stats.get('total_documents', 0)),
                    'total_chunks': int(stats.get('total_chunks', 0)),
                    'total_size_mb': round(
                        int(stats.get('avg_chunk_length', 0)) * 
                        int(stats.get('total_chunks', 0)) / (1024 * 1024), 
                        2
                    ),
                    'embedding_model': settings.EMBEDDING_MODEL
                }
                
                logger.info(f"✓ Statistics: {result['total_documents']} docs, {result['total_chunks']} chunks")
                return result
            
            # Fallback jika function tidak return data
            return {
                'total_documents': 0,
                'total_chunks': 0,
                'total_size_mb': 0,
                'embedding_model': settings.EMBEDDING_MODEL
            }
            
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            
            # Fallback: calculate manually
            try:
                logger.info("Using fallback calculation...")
                response = self.supabase.table(self.table_name).select(
                    "metadata, content"
                ).execute()
                
                if not response.data:
                    return {
                        'total_documents': 0,
                        'total_chunks': 0,
                        'total_size_mb': 0,
                        'embedding_model': settings.EMBEDDING_MODEL
                    }
                
                unique_sources = set()
                total_chars = 0
                
                for item in response.data:
                    metadata = item.get('metadata', {})
                    source = metadata.get('source')
                    if source:
                        unique_sources.add(source)
                    total_chars += len(item.get('content', ''))
                
                return {
                    'total_documents': len(unique_sources),
                    'total_chunks': len(response.data),
                    'total_size_mb': round(total_chars / (1024 * 1024), 2),
                    'embedding_model': settings.EMBEDDING_MODEL
                }
                
            except Exception as fallback_error:
                logger.error(f"Fallback calculation failed: {fallback_error}")
                raise
    
    async def search_documents(
        self, 
        query: str, 
        top_k: int = 5,
        filter_source: Optional[str] = None
    ) -> List[Dict]:
        """
        Search for relevant documents using Supabase RPC
        
        Args:
            query: Search query
            top_k: Number of results
            filter_source: Optional source filter
        
        Returns:
            List of search results with similarity scores
        """
        try:
            logger.info(f"Searching documents for: {query[:50]}...")
            
            # Generate query embedding
            query_embedding = self.embedding_model.encode(query).tolist()
            
            # Build RPC params
            rpc_params = {
                "query_embedding": query_embedding,
                "match_count": top_k,
            }
            
            if filter_source:
                rpc_params["filter_source"] = filter_source
            
            # Call Supabase RPC function
            response = self.supabase.rpc("match_documents", rpc_params).execute()
            
            if not response.data:
                logger.warning("No results found")
                return []
            
            # Format results
            results = []
            for doc in response.data:
                results.append({
                    'content': doc.get('content', ''),
                    'metadata': doc.get('metadata', {}),
                    'distance': float(doc.get('distance'))
                })
            
            logger.info(f"✓ Found {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
    async def delete_document(self, source: str) -> bool:
        """
        Delete a document by source name
        
        Args:
            source: Source name of the document
        
        Returns:
            True if deleted, False otherwise
        """
        try:
            logger.info(f"Deleting document: {source}")
            
            # Delete using metadata filter
            # Note: Supabase Python client syntax untuk JSONB query
            response = self.supabase.table(self.table_name) \
                .delete() \
                .eq('metadata->>source', source) \
                .execute()
            
            # Check if any rows were deleted
            deleted_count = len(response.data) if response.data else 0
            
            if deleted_count > 0:
                logger.success(f"✓ Deleted {deleted_count} chunks from {source}")
                return True
            else:
                logger.warning(f"No chunks found for source: {source}")
                return False
            
        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            
            # Try alternative method
            try:
                logger.info("Trying alternative delete method...")
                
                # First, get all matching records
                select_response = self.supabase.table(self.table_name) \
                    .select("id, metadata") \
                    .execute()
                
                if not select_response.data:
                    return False
                
                # Filter manually and collect IDs
                ids_to_delete = []
                for item in select_response.data:
                    metadata = item.get('metadata', {})
                    if metadata.get('source') == source:
                        ids_to_delete.append(item['id'])
                
                if not ids_to_delete:
                    logger.warning(f"No matching documents found for: {source}")
                    return False
                
                # Delete by IDs
                for doc_id in ids_to_delete:
                    self.supabase.table(self.table_name) \
                        .delete() \
                        .eq('id', doc_id) \
                        .execute()
                
                logger.success(f"✓ Deleted {len(ids_to_delete)} chunks")
                return True
                
            except Exception as fallback_error:
                logger.error(f"Alternative delete also failed: {fallback_error}")
                raise