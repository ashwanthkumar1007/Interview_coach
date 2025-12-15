"""
Interview API routes.
Handles HTTP concerns, validation, and response formatting.
Business logic delegated to InterviewService.
"""

import logging
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from services.interview_service import InterviewService
from schemas.interview_schemas import (
    AskRequest,
    AskResponse,
    HealthResponse,
    ErrorResponse,
    MessageResponse
)

logger = logging.getLogger(__name__)

# Create router
interview_router = APIRouter(
    prefix="/interview",
    tags=["interview"],
    responses={
        500: {"model": ErrorResponse, "description": "Internal server error"},
        400: {"model": ErrorResponse, "description": "Bad request"}
    }
)


# ============================================================================
# Dependency Injection
# ============================================================================

def get_interview_service(request: Request) -> InterviewService:
    """
    Dependency to get InterviewService instance.
    
    This approach uses dependency injection which provides:
    - Easy testing (can mock the service)
    - Explicit dependencies
    - Better error handling
    - Cleaner separation of concerns
    
    Args:
        request: FastAPI request object
        
    Returns:
        InterviewService instance
        
    Raises:
        HTTPException: If service cannot be initialized
    """
    try:
        # Check if graph exists in app state
        if not hasattr(request.app.state, 'graph') or request.app.state.graph is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Graph service not initialized. Please wait for application startup."
            )
        
        # Return service instance with graph
        return InterviewService(graph=request.app.state.graph)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to initialize InterviewService: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initialize interview service"
        )


# ============================================================================
# API Endpoints
# ============================================================================

@interview_router.post(
    "/ask",
    response_model=AskResponse,
    status_code=status.HTTP_200_OK,
    summary="Ask a question in the interview",
    description="Send a message and receive responses from the interview agent"
)
async def ask(
    request: AskRequest,
    service: Annotated[InterviewService, Depends(get_interview_service)]
):
    """
    Process a user message through the interview graph.
    
    Args:
        request: Request containing user message and thread ID
        service: Injected InterviewService instance
    
    Returns:
        AskResponse with all responses from the graph
        
    Raises:
        HTTPException: On validation or processing errors
    """
    start_time = time.time()
    
    try:
        logger.info(f"Received ask request for thread_id={request.thread_id}")
        
        # Process message through service
        responses = service.process_message(
            user_message=request.user_message,
            thread_id=request.thread_id
        )
        
        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        # Build response
        response = AskResponse(
            thread_id=request.thread_id,
            user_message=request.user_message,
            responses=responses,
            last_response=responses[-1] if responses else None,
            metadata={"processing_time_ms": processing_time_ms}
        )
        
        logger.info(
            f"Successfully processed request for thread_id={request.thread_id} "
            f"in {processing_time_ms}ms"
        )
        
        return response
        
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except RuntimeError as e:
        logger.error(f"Processing error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while processing your request"
        )


@interview_router.post(
    "/ask/stream",
    status_code=status.HTTP_200_OK,
    summary="Stream interview responses",
    description="Stream responses in real-time as they're generated"
)
async def ask_stream(
    request: AskRequest,
    service: Annotated[InterviewService, Depends(get_interview_service)]
):
    """
    Stream responses from the interview graph in real-time.
    Useful for long conversations or progressive UI updates.
    
    Args:
        request: Request containing user message and thread ID
        service: Injected InterviewService instance
    
    Returns:
        StreamingResponse with Server-Sent Events (SSE)
        
    Raises:
        HTTPException: On validation or processing errors
    """
    try:
        logger.info(f"Received stream request for thread_id={request.thread_id}")
        
        def event_generator():
            """Generate SSE events from graph stream."""
            try:
                for response in service.stream_message(
                    user_message=request.user_message,
                    thread_id=request.thread_id
                ):
                    # Format as SSE event
                    yield f"data: {response.model_dump_json()}\n\n"
                
                # Send completion event
                yield "data: {\"status\": \"complete\"}\n\n"
                
            except Exception as e:
                logger.error(f"Error in stream: {str(e)}", exc_info=True)
                error_data = ErrorResponse(detail=str(e))
                yield f"data: {error_data.model_dump_json()}\n\n"
        
        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            }
        )
        
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initialize stream"
        )


@interview_router.get(
    "/conversation/{thread_id}",
    status_code=status.HTTP_200_OK,
    summary="Get conversation state",
    description="Retrieve the current state of a conversation thread"
)
async def get_conversation(
    thread_id: str,
    service: Annotated[InterviewService, Depends(get_interview_service)]
):
    """
    Retrieve conversation state for a specific thread.
    
    Args:
        thread_id: Session identifier
        service: Injected InterviewService instance
    
    Returns:
        Conversation state including messages and metadata
        
    Raises:
        HTTPException: If thread not found or retrieval fails
    """
    try:
        logger.info(f"Retrieving conversation state for thread_id={thread_id}")
        
        state = service.get_conversation_state(thread_id)
        
        return state
        
    except RuntimeError as e:
        logger.error(f"Failed to retrieve conversation: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation state"
        )


@interview_router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Check if the interview service is ready"
)
async def health(
    service: Annotated[InterviewService, Depends(get_interview_service)]
):
    """
    Perform health check on the interview service.
    
    Args:
        service: Injected InterviewService instance
    
    Returns:
        HealthResponse with service status
    """
    try:
        health_status = service.health_check()
        
        # Determine overall status
        overall_status = "ok" if all(health_status.values()) else "degraded"
        
        return HealthResponse(
            status=overall_status,
            **health_status
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}", exc_info=True)
        return HealthResponse(
            status="error",
            graph_ready=False,
            checkpointer_ready=False
        )