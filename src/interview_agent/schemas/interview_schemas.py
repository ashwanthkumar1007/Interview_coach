"""
Pydantic schemas for interview API requests and responses.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """Request model for asking a question in an interview."""
    user_message: str = Field(..., min_length=1, description="The user's message")
    thread_id: str = Field(..., min_length=1, description="Session thread ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_message": "Hi, I want to prepare for Data science interview",
                "thread_id": "user_123_session_1"
            }
        }


class MessageResponse(BaseModel):
    """Individual message in the response stream."""
    content: str = Field(..., description="Message content")
    type: str = Field(..., description="Message type (e.g., HumanMessage, AIMessage)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "content": "Great, please provide the level of difficult of the interview <easy, medium, hard>",
                "type": "AIMessage"
            }
        }


class AskResponse(BaseModel):
    """Response model for the ask endpoint."""
    thread_id: str = Field(..., description="Session thread ID")
    user_message: str = Field(..., description="Original user message")
    responses: List[MessageResponse] = Field(default_factory=list, description="All responses from the graph")
    last_response: Optional[MessageResponse] = Field(None, description="Most recent response")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "thread_id": "user_123_session_1",
                "user_message": "Tell me about your experience",
                "responses": [
                    {
                        "content": "I have 5 years of experience...",
                        "type": "AIMessage"
                    }
                ],
                "last_response": {
                    "content": "I have 5 years of experience...",
                    "type": "AIMessage"
                },
                "metadata": {"processing_time_ms": 1234}
            }
        }


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Service status")
    graph_ready: bool = Field(..., description="Whether the graph is initialized")
    checkpointer_ready: bool = Field(default=True, description="Whether the checkpointer is ready")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "ok",
                "graph_ready": True,
                "checkpointer_ready": True
            }
        }


class ErrorResponse(BaseModel):
    """Error response model."""
    detail: str = Field(..., description="Error detail message")
    error_type: Optional[str] = Field(None, description="Type of error")
    
    class Config:
        json_schema_extra = {
            "example": {
                "detail": "Graph not initialized",
                "error_type": "InitializationError"
            }
        }