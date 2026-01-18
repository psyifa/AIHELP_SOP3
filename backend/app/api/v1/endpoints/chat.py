"""
Chat Endpoints
Handle chat and query interactions
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
from loguru import logger
from app.services.rag_service import RAGService

router = APIRouter()

# Initialize RAG service
rag_service = RAGService()


class ChatRequest(BaseModel):
    """Chat request model"""
    query: str
    use_context: bool = True
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Chat response model"""
    answer: str
    sources: List[Dict]
    conversation_id: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    details: Dict

@router.options("/query")
async def options_chat_query():
    return {}

@router.post("/query", response_model=ChatResponse)
async def chat_query(request: ChatRequest):
    """
    Process user query with RAG
    
    Args:
        request: Chat request with query and options
        
    Returns:
        ChatResponse with answer and sources
    """
    try:
        logger.info(f"Received chat query: {request.query[:50]}...")
        
        # Process query through RAG service
        result = await rag_service.query(
            query=request.query,
            use_context=request.use_context,
            conversation_id=request.conversation_id
        )
        
        return ChatResponse(
            answer=result['answer'],
            sources=result['sources'],
            conversation_id=result.get('conversation_id')
        )
        
    except Exception as e:
        logger.error(f"Error processing chat query: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Check RAG service health
    
    Returns:
        Health status and details
    """
    try:
        details = rag_service.health_check()
        
        return HealthResponse(
            status="healthy",
            details=details
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Health check failed: {str(e)}"
        )