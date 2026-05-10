"""Simple Interview API using LangGraph"""

import json
import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from langchain_core.messages import HumanMessage
from interview_agent.agents.schemas.interview_agents_output_schema import OverallState

logger = logging.getLogger(__name__)
interview_router = APIRouter(prefix="/interview", tags=["interview"])


def get_graph(request: Request):
    """Get graph from app state"""
    if not hasattr(request.app.state, 'graph') or request.app.state.graph is None:
        raise HTTPException(status_code=500, detail="Graph not initialized")
    return request.app.state.graph


# ============================================================================
# API Endpoints
# ============================================================================

@interview_router.post("/ask")
async def ask(
    user_message: str,
    thread_id: str,
    graph=Depends(get_graph)
):
    """
    Simple endpoint to get graph response.
    
    Args:
        user_message: The user's message
        thread_id: Session thread ID
    
    Returns: JSON with responses from graph stream
    """
    try:
        config = {"configurable": {"thread_id": thread_id}}
        
        # Stream from graph and collect responses
        responses = []
        for chunk in graph.stream(
            input=OverallState(messages=[HumanMessage(content=user_message)]),
            config=config,
            stream_mode="values"
        ):
            last_message = chunk["messages"][-1]
            responses.append({
                "content": last_message.content,
                "type": type(last_message).__name__
            })
        
        return {
            "thread_id": thread_id,
            "user_message": user_message,
            "responses": responses,
            "last_response": responses[-1] if responses else None
        }
        
    except Exception as e:
        logger.error(f"Error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@interview_router.get("/health")
async def health(graph=Depends(get_graph)):
    """Check if graph is ready"""
    return {"status": "ok", "graph_ready": True}

