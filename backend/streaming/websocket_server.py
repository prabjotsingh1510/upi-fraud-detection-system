from fastapi import WebSocket, WebSocketDisconnect
from typing import List
import json
import logging

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        # Convert message to JSON string if it's a dict
        message_str = json.dumps(message)
        
        # Create a list of connections to remove if they fail
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message_str)
            except Exception as e:
                logging.error(f"Error broadcasting to a websocket: {e}")
                disconnected.append(connection)
                
        # Cleanup broken connections
        for conn in disconnected:
            self.disconnect(conn)

manager = ConnectionManager()
