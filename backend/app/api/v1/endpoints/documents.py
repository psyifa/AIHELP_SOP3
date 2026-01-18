"""
Documents Endpoints
Handle document management operations
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Dict, Optional
from loguru import logger
from app.services.document_service import DocumentService

router = APIRouter()

# Initialize document service
doc_service = DocumentService()


class DocumentInfo(BaseModel):
    """Document information model"""
    source: str
    num_chunks: int
    file_size: int
    created_at: str


class StatisticsResponse(BaseModel):
    """Statistics response model"""
    total_documents: int
    total_chunks: int
    total_size_mb: float
    embedding_model: str


class SearchRequest(BaseModel):
    """Search request model"""
    query: str
    top_k: int = 5


class SearchResult(BaseModel):
    """Search result model"""
    content: str
    metadata: Dict
    similarity: float


class DeleteResponse(BaseModel):
    """Delete response model"""
    success: bool
    message: str

@router.options("/list")
async def options_documents_list():
    return {}

@router.options("/stats")
async def options_documents_stats():
    return {}

@router.get("/list", response_model=List[DocumentInfo])
async def list_documents():
    """
    Get list of all documents in the vector store
    
    Returns:
        List of documents with metadata
    """
    try:
        logger.info("Fetching document list")
        documents = await doc_service.list_documents()
        
        return documents
        
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error listing documents: {str(e)}"
        )


@router.get("/stats", response_model=StatisticsResponse)
async def get_statistics():
    """
    Get document statistics
    
    Returns:
        Statistics about stored documents
    """
    try:
        logger.info("Fetching document statistics")
        stats = await doc_service.get_statistics()
        
        return StatisticsResponse(**stats)
        
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error getting statistics: {str(e)}"
        )


@router.post("/search", response_model=List[SearchResult])
async def search_documents(request: SearchRequest):
    """
    Search for documents using semantic similarity
    
    Args:
        request: Search request with query and top_k
        
    Returns:
        List of relevant documents with similarity scores
    """
    try:
        logger.info(f"Searching documents for query: {request.query[:50]}...")
        
        results = await doc_service.search_documents(
            query=request.query,
            top_k=request.top_k
        )
        
        return [SearchResult(**result) for result in results]
        
    except Exception as e:
        logger.error(f"Error searching documents: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error searching documents: {str(e)}"
        )


@router.delete("/delete", response_model=DeleteResponse)
async def delete_document(
    source: str = Query(..., description="Source name of document to delete")
):
    """
    Delete a document and all its chunks
    
    Args:
        source: Source name of the document to delete
        
    Returns:
        Delete operation result
    """
    try:
        logger.info(f"Deleting document: {source}")
        
        success = await doc_service.delete_document(source)
        
        if success:
            return DeleteResponse(
                success=True,
                message=f"Successfully deleted document: {source}"
            )
        else:
            return DeleteResponse(
                success=False,
                message=f"Document not found: {source}"
            )
        
    except Exception as e:
        logger.error(f"Error deleting document: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting document: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """
    Check document service health
    
    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "document_service"
    }