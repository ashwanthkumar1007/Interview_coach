import json
from fastapi import WebSocket
from interview_agent.core.logging_config import logger

class ConnectionManager:
    """
    Mediator (Infrastructure Layer)
    --------------------------------
    Responsible for managing all active WebSocket connections.

    Acts as the 'mediator' so that endpoints (controllers) and services
    don't need to directly track/manage socket connections.
    """

    def __init__(self):
        # Store active connections keyed by user_id
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_id: str) -> None:
        """
        Accepts a new WebSocket connection and registers it.
        Equivalent to 'mediator.addColleague(user)' in classic mediator pattern.
        """
        await websocket.accept()
        self.active_connections[user_id] = websocket
        logger.info(f"User {user_id} connected. Total: {len(self.active_connections)}")

    def disconnect(self, user_id: str) -> None:
        """
        Removes a WebSocket connection when user disconnects.
        Equivalent to 'mediator.removeColleague(user)'.
        """
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            logger.info(f"User {user_id} disconnected. Total: {len(self.active_connections)}")

    async def send_to_user(self, user_id: str, message: str) -> None:
        """
        Sends a message to a specific user.
        Equivalent to 'mediator.send(msg, sender, receiver)'.
        """
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            await websocket.send_text(json.dumps({"message": message}))

    async def broadcast(self, message: str) -> None:
        """
        Sends a message to all connected users.
        Equivalent to 'mediator.broadcast(msg)'.
        """
        for user_id, websocket in self.active_connections.items():
            await websocket.send_text(message)

    def get_active_users(self) -> list[str]:
        """
        Returns list of currently connected user IDs.
        Useful for tracking presence.
        """
        return list(self.active_connections.keys())


connectionManager = ConnectionManager()