"""
WebSocket manager for real-time updates
"""
from fastapi import WebSocket
from typing import List, Dict
import json
import asyncio


class ConnectionManager:
    """Manage WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.analytics_cache: Dict = {}
    
    async def connect(self, websocket: WebSocket):
        """Accept new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"✅ WebSocket client connected. Total: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        self.active_connections.remove(websocket)
        print(f"❌ WebSocket client disconnected. Total: {len(self.active_connections)}")
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"Error sending to client: {e}")
                disconnected.append(connection)
        
        # Remove disconnected clients
        for conn in disconnected:
            if conn in self.active_connections:
                self.active_connections.remove(conn)
    
    async def send_analytics_update(self, analytics: dict):
        """Send analytics update to all clients"""
        self.analytics_cache = analytics
        await self.broadcast({
            'type': 'analytics_update',
            'data': analytics
        })
    
    async def send_table_update(self, table_id: int, status: dict):
        """Send table status update"""
        await self.broadcast({
            'type': 'table_update',
            'table_id': table_id,
            'data': status
        })
    
    async def send_alert(self, alert_type: str, message: str, table_id: int = None):
        """Send alert to all clients"""
        await self.broadcast({
            'type': 'alert',
            'alert_type': alert_type,
            'message': message,
            'table_id': table_id
        })


# Global connection manager
manager = ConnectionManager()
