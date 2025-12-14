"""CrewAI Human Input Monkey Patch - DEBUG VERSION"""

import asyncio
import json
import threading
import builtins
from infrastructure.websocket_connection_manager import connectionManager
import uuid
import time

# Global storage for pending responses
pending_human_inputs = {}

def custom_human_input(self, final_answer: str) -> str:
    """
    DEBUG: Custom human input handler with extensive logging
    """
    timestamp = time.time()
    thread_name = threading.current_thread().name
    
    print(f"🔧 PATCH: [{timestamp}] === HUMAN INPUT STARTED ===")
    print(f"🔧 PATCH: [{timestamp}] Thread: {thread_name}")
    print(f"🔧 PATCH: [{timestamp}] Final answer: {final_answer}")
    
    # Generate unique request ID
    request_id = str(uuid.uuid4())
    print(f"🔧 PATCH: [{timestamp}] Generated request ID: {request_id}")

    # Create the prompt message
    prompt = (
        "\n\n=====\n"
        "## HUMAN FEEDBACK: Provide feedback on the Final Result and Agent's actions.\n"
        "Please follow these guidelines:\n"
        " - If you are happy with the result, simply hit Enter without typing anything.\n"
        " - Otherwise, provide specific improvement requests.\n"
        " - You can provide multiple rounds of feedback until satisfied.\n"
        "=====\n"
    )
    
    # Initialize storage for this request
    pending_human_inputs[request_id] = {
        'response': None,
        'received': False,
        'created_at': timestamp,
        'thread': thread_name
    }
    
    print(f"🔧 PATCH: [{timestamp}] Stored request in pending_human_inputs")
    print(f"🔧 PATCH: [{timestamp}] Current pending requests: {list(pending_human_inputs.keys())}")
    
    # Send message via WebSocket
    async def send_message():
        send_timestamp = time.time()
        message = {
            "type": "human_input_request",
            "prompt": prompt,
            "final_answer": final_answer,
            "request_id": request_id,
            "timestamp": send_timestamp
        }
        
        print(f"🔧 PATCH: [{send_timestamp}] Sending WebSocket message: {message}")
        await connectionManager.broadcast(json.dumps(message))
        print(f"🔧 PATCH: [{send_timestamp}] WebSocket broadcast completed")
    
    # Send the message
    if hasattr(builtins, "FASTAPI_LOOP"):
        try:
            print(f"🔧 PATCH: [{timestamp}] FASTAPI_LOOP found, sending message...")
            future = asyncio.run_coroutine_threadsafe(send_message(), builtins.FASTAPI_LOOP)
            future.result(timeout=10.0)  # Increased timeout
            print(f"🔧 PATCH: [{timestamp}] ✅ WebSocket message sent successfully")
        except Exception as e:
            print(f"❌ PATCH: [{timestamp}] Failed to send WebSocket message: {e}")
            import traceback
            print(f"❌ PATCH: [{timestamp}] Traceback: {traceback.format_exc()}")
    else:
        print(f"❌ PATCH: [{timestamp}] FASTAPI_LOOP not available")
    
    # Start polling for response
    print(f"🔧 PATCH: [{timestamp}] Starting polling loop...")
    
    timeout_seconds = 300  # 5 minutes
    poll_interval = 0.5   # Poll every 500ms
    start_time = time.time()
    poll_count = 0
    
    while time.time() - start_time < timeout_seconds:
        poll_count += 1
        current_time = time.time()
        
        # Log every 10th poll (every 5 seconds)
        if poll_count % 10 == 0:
            print(f"🔧 PATCH: [{current_time}] Poll #{poll_count} - Still waiting for {request_id}")
            print(f"🔧 PATCH: [{current_time}] Pending requests: {list(pending_human_inputs.keys())}")
            if request_id in pending_human_inputs:
                req_info = pending_human_inputs[request_id]
                print(f"🔧 PATCH: [{current_time}] Request {request_id} status: received={req_info['received']}, response='{req_info['response']}'")
        
        # Check for response
        if request_id in pending_human_inputs and pending_human_inputs[request_id]['received']:
            response = pending_human_inputs[request_id]['response']
            response_time = time.time()
            
            print(f"🔧 PATCH: [{response_time}] ✅ RESPONSE RECEIVED!")
            print(f"🔧 PATCH: [{response_time}] Request ID: {request_id}")
            print(f"🔧 PATCH: [{response_time}] Response: '{response}'")
            print(f"🔧 PATCH: [{response_time}] Polls needed: {poll_count}")
            print(f"🔧 PATCH: [{response_time}] Total wait time: {response_time - start_time:.2f}s")
            
            # Cleanup
            del pending_human_inputs[request_id]
            print(f"🔧 PATCH: [{response_time}] Cleaned up request {request_id}")
            
            # Return response or original if empty
            final_result = response if response and response.strip() else final_answer
            print(f"🔧 PATCH: [{response_time}] Returning: '{final_result}'")
            return final_result
        
        # Sleep briefly to avoid busy waiting
        time.sleep(poll_interval)
    
    # Timeout occurred
    timeout_time = time.time()
    print(f"❌ PATCH: [{timeout_time}] ⏰ TIMEOUT after {poll_count} polls")
    print(f"❌ PATCH: [{timeout_time}] Request {request_id} never received response")
    print(f"❌ PATCH: [{timeout_time}] Final pending requests: {list(pending_human_inputs.keys())}")
    
    # Cleanup
    if request_id in pending_human_inputs:
        del pending_human_inputs[request_id]
        print(f"❌ PATCH: [{timeout_time}] Cleaned up timed-out request {request_id}")
    
    print(f"❌ PATCH: [{timeout_time}] Returning original final_answer due to timeout")
    return final_answer

def set_human_input_response(request_id: str, response: str):
    """
    DEBUG: Called by WebSocket route when human provides input
    """
    timestamp = time.time()
    thread_name = threading.current_thread().name
    
    print(f"🔧 HELPER: [{timestamp}] === RESPONSE HANDLER CALLED ===")
    print(f"🔧 HELPER: [{timestamp}] Thread: {thread_name}")
    print(f"🔧 HELPER: [{timestamp}] Request ID: '{request_id}' (type: {type(request_id)})")
    print(f"🔧 HELPER: [{timestamp}] Response: '{response}' (type: {type(response)})")
    print(f"🔧 HELPER: [{timestamp}] Current pending requests: {list(pending_human_inputs.keys())}")
    
    if request_id in pending_human_inputs:
        print(f"🔧 HELPER: [{timestamp}] ✅ Found matching request!")
        print(f"🔧 HELPER: [{timestamp}] Before update: {pending_human_inputs[request_id]}")
        
        pending_human_inputs[request_id]['response'] = response
        pending_human_inputs[request_id]['received'] = True
        pending_human_inputs[request_id]['responded_at'] = timestamp
        
        print(f"🔧 HELPER: [{timestamp}] After update: {pending_human_inputs[request_id]}")
        print(f"🔧 HELPER: [{timestamp}] ✅ Response stored successfully for: {request_id}")
        return True
    else:
        print(f"❌ HELPER: [{timestamp}] ❌ No matching request found!")
        print(f"❌ HELPER: [{timestamp}] Looking for: '{request_id}'")
        print(f"❌ HELPER: [{timestamp}] Available requests: {list(pending_human_inputs.keys())}")
        
        # Show detailed comparison
        for existing_id in pending_human_inputs.keys():
            print(f"❌ HELPER: [{timestamp}] Compare '{request_id}' == '{existing_id}': {request_id == existing_id}")
            print(f"❌ HELPER: [{timestamp}] Types: {type(request_id)} vs {type(existing_id)}")
        
        return False

# Apply the monkey patch
try:
    from crewai.agents.agent_builder.base_agent_executor_mixin import CrewAgentExecutorMixin
    
    # Apply the patch
    CrewAgentExecutorMixin._ask_human_input = custom_human_input
    
    print("✅ PATCH: CrewAI human input monkey patch applied successfully")
    
except Exception as e:
    print(f"❌ PATCH: Failed to apply monkey patch: {e}")