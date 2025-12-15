"""
Interview service containing business logic for interview operations.
Handles graph interactions and message processing.
"""

import logging
from typing import List, Dict, Any, Generator
from langchain_core.messages import HumanMessage

from agents.schemas.interview_agents_output_schema import OverallState
from schemas.interview_schemas import MessageResponse
from core.logging_config import get_logger

logger = get_logger(__name__)


class InterviewService:
    """
    Service class for handling interview logic.
    Separates business logic from API routing concerns.
    """
    
    def __init__(self, graph):
        """
        Initialize the interview service.
        
        Args:
            graph: Compiled LangGraph instance
        """
        self.graph = graph
        logger.info("InterviewService initialized")
    
    def process_message(
        self,
        user_message: str,
        thread_id: str,
        stream_mode: str = "values"
    ) -> List[MessageResponse]:
        """
        Process a user message through the graph and return responses.
        
        Args:
            user_message: The user's input message
            thread_id: Session identifier for maintaining conversation context
            stream_mode: Graph streaming mode (default: "values")
        
        Returns:
            List of MessageResponse objects containing all graph responses
            
        Raises:
            ValueError: If invalid parameters provided
            RuntimeError: If graph processing fails
        """
        if not user_message or not user_message.strip():
            raise ValueError("User message cannot be empty")
        
        if not thread_id or not thread_id.strip():
            raise ValueError("Thread ID cannot be empty")
        
        try:
            logger.info(f"Processing message for thread_id={thread_id}")
            
            # Configure graph with thread context
            config = {"configurable": {"thread_id": thread_id}}
            
            # Create input state
            input_state = OverallState(
                messages=[HumanMessage(content=user_message)]
            )
            
            # Stream from graph and collect responses
            responses = []
            for chunk in self.graph.stream(
                input=input_state,
                config=config,
                stream_mode=stream_mode
            ):
                if "messages" not in chunk or not chunk["messages"]:
                    logger.warning(f"Chunk missing messages: {chunk}")
                    continue
                
                last_message = chunk["messages"][-1]
                response = MessageResponse(
                    content=last_message.content,
                    type=type(last_message).__name__
                )
                responses.append(response)
            
            logger.info(f"Processed {len(responses)} responses for thread_id={thread_id}")
            return responses
            
        except Exception as e:
            logger.error(
                f"Error processing message for thread_id={thread_id}: {str(e)}",
                exc_info=True
            )
            raise RuntimeError(f"Failed to process message: {str(e)}") from e
    
    def stream_message(
        self,
        user_message: str,
        thread_id: str,
        stream_mode: str = "values"
    ) -> Generator[MessageResponse, None, None]:
        """
        Stream responses from the graph in real-time.
        Useful for long-running conversations or streaming responses to client.
        
        Args:
            user_message: The user's input message
            thread_id: Session identifier
            stream_mode: Graph streaming mode
            
        Yields:
            MessageResponse objects as they're generated
            
        Raises:
            ValueError: If invalid parameters provided
            RuntimeError: If graph streaming fails
        """
        if not user_message or not user_message.strip():
            raise ValueError("User message cannot be empty")
        
        if not thread_id or not thread_id.strip():
            raise ValueError("Thread ID cannot be empty")
        
        try:
            logger.info(f"Streaming message for thread_id={thread_id}")
            
            config = {"configurable": {"thread_id": thread_id}}
            input_state = OverallState(
                messages=[HumanMessage(content=user_message)]
            )
            
            for chunk in self.graph.stream(
                input=input_state,
                config=config,
                stream_mode=stream_mode
            ):
                if "messages" not in chunk or not chunk["messages"]:
                    continue
                
                last_message = chunk["messages"][-1]
                yield MessageResponse(
                    content=last_message.content,
                    type=type(last_message).__name__
                )
            
            logger.info(f"Finished streaming for thread_id={thread_id}")
            
        except Exception as e:
            logger.error(
                f"Error streaming message for thread_id={thread_id}: {str(e)}",
                exc_info=True
            )
            raise RuntimeError(f"Failed to stream message: {str(e)}") from e
    
    def get_conversation_state(self, thread_id: str) -> Dict[str, Any]:
        """
        Retrieve the current conversation state for a thread.
        
        Args:
            thread_id: Session identifier
            
        Returns:
            Dictionary containing the conversation state
            
        Raises:
            RuntimeError: If state retrieval fails
        """
        try:
            config = {"configurable": {"thread_id": thread_id}}
            state = self.graph.get_state(config)
            
            return {
                "thread_id": thread_id,
                "messages": state.values.get("messages", []),
                "metadata": state.metadata,
                "next_actions": state.next
            }
            
        except Exception as e:
            logger.error(
                f"Error retrieving state for thread_id={thread_id}: {str(e)}",
                exc_info=True
            )
            raise RuntimeError(f"Failed to retrieve conversation state: {str(e)}") from e
    
    def health_check(self) -> Dict[str, bool]:
        """
        Perform a health check on the graph service.
        
        Returns:
            Dictionary with health status indicators
        """
        try:
            # Check if graph is accessible
            graph_ready = self.graph is not None
            
            # Optionally perform a lightweight graph operation
            # to verify it's actually functional (uncomment if needed)
            # test_config = {"configurable": {"thread_id": "health_check"}}
            # self.graph.get_state(test_config)
            
            return {
                "graph_ready": graph_ready,
                "checkpointer_ready": True  # Add actual checkpointer check if needed
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}", exc_info=True)
            return {
                "graph_ready": False,
                "checkpointer_ready": False
            }