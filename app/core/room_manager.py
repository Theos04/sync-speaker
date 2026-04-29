import asyncio
import json
import logging
from typing import Dict, Set, Optional, Any
from datetime import datetime, timedelta
import redis.asyncio as aioredis
from fastapi import WebSocket
from .config import settings

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.redis: Optional[aioredis.Redis] = None
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}
        self.host_connections: Dict[str, str] = {}
        
    async def init_redis(self):
        """Initialize Redis connection pool"""
        self.redis = await aioredis.from_url(
            settings.REDIS_URL,
            max_connections=settings.REDIS_MAX_CONNECTIONS,
            decode_responses=True
        )
    
    async def create_room(self, room_id: str, host_id: str) -> bool:
        """Create a new room with Redis storage"""
        room_key = f"room:{room_id}"
        
        # Check if room exists
        if await self.redis.exists(room_key):
            return False
        
        # Store room data
        room_data = {
            "host_id": host_id,
            "created_at": datetime.now().isoformat(),
            "clients": json.dumps([]),
            "current_time": 0,
            "is_playing": 0,
            "audio_url": ""
        }
        
        await self.redis.hset(room_key, mapping=room_data)
        await self.redis.expire(room_key, settings.ROOM_TIMEOUT)
        
        self.active_connections[room_id] = {}
        self.host_connections[room_id] = host_id
        
        return True
    
    async def connect_client(self, room_id: str, client_id: str, websocket: WebSocket):
        """Connect a client to a room"""
        await websocket.accept()
        
        if room_id not in self.active_connections:
            self.active_connections[room_id] = {}
        
        self.active_connections[room_id][client_id] = websocket
        
        # Update Redis
        room_key = f"room:{room_id}"
        clients_json = await self.redis.hget(room_key, "clients")
        clients = json.loads(clients_json) if clients_json else []
        clients.append(client_id)
        await self.redis.hset(room_key, "clients", json.dumps(clients))
        
        logger.info(f"Client {client_id} connected to room {room_id}")
    
    async def disconnect_client(self, room_id: str, client_id: str):
        """Disconnect a client from a room"""
        if room_id in self.active_connections:
            self.active_connections[room_id].pop(client_id, None)
            
            if not self.active_connections[room_id]:
                del self.active_connections[room_id]
            
            # Update Redis
            room_key = f"room:{room_id}"
            clients_json = await self.redis.hget(room_key, "clients")
            clients = json.loads(clients_json) if clients_json else []
            if client_id in clients:
                clients.remove(client_id)
                await self.redis.hset(room_key, "clients", json.dumps(clients))
    
    async def broadcast_to_room(
        self, 
        room_id: str, 
        message: Dict[str, Any], 
        exclude_client: Optional[str] = None
    ):
        """Broadcast message to all clients in a room"""
        if room_id in self.active_connections:
            for client_id, connection in self.active_connections[room_id].items():
                if exclude_client and client_id == exclude_client:
                    continue
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending to {client_id}: {e}")
    
    async def get_room_state(self, room_id: str) -> Dict[str, Any]:
        """Get current room state from Redis"""
        room_key = f"room:{room_id}"
        data = await self.redis.hgetall(room_key)
        if data:
            clients_str = data.get("clients", "[]")
            data["clients"] = json.loads(clients_str) if clients_str else []
        return data or {}

manager = ConnectionManager()
