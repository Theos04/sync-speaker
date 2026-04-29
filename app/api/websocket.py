from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Optional
import uuid
import logging
import time
from ..core.room_manager import manager
from ..core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

@router.websocket("/ws/{room_id}/{client_type}")
async def websocket_endpoint(
    websocket: WebSocket,
    room_id: str,
    client_type: str
):
    client_id = str(uuid.uuid4())
    
    try:
        # Validate client type
        if client_type not in ["host", "client"]:
            await websocket.close(code=1008, reason="Invalid client type")
            return
        
        if client_type == "host":
            # Check if room already has a host
            if room_id in manager.host_connections:
                await websocket.close(code=1008, reason="Room already has a host")
                return
            
            # Create room
            success = await manager.create_room(room_id, client_id)
            if not success:
               logger.warning(f"Room {room_id} already exists or failed creation")
               
            await manager.connect_client(room_id, client_id, websocket)
            
            # Send initial state
            await websocket.send_json({
                "type": "connection_established",
                "client_id": client_id,
                "role": "host"
            })
            
        else:  # client
            # Verify room exists
            room_state = await manager.get_room_state(room_id)
            if not room_state:
                await websocket.close(code=1008, reason="Room not found")
                return
            
            # Check client limit
            if len(room_state.get("clients", [])) >= settings.MAX_CLIENTS_PER_ROOM:
                await websocket.close(code=1008, reason="Room is full")
                return
            
            await manager.connect_client(room_id, client_id, websocket)
            
            # Send initial sync state
            await websocket.send_json({
                "type": "connection_established",
                "client_id": client_id,
                "role": "client",
                "sync_state": {
                    "current_time": float(room_state.get("current_time", 0)),
                    "is_playing": bool(int(room_state.get("is_playing", 0))),
                    "audio_url": room_state.get("audio_url", "")
                }
            })
        
        # Handle messages
        async for message in websocket.iter_json():
            await handle_message(room_id, client_id, message)
            
    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected from room {room_id}")
        await manager.disconnect_client(room_id, client_id)
        
        if client_type == "host":
            manager.host_connections.pop(room_id, None)
            # Notify clients that host disconnected
            await manager.broadcast_to_room(room_id, {
                "type": "host_disconnected"
            })
            
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close(code=1011, reason="Internal server error")

async def handle_message(room_id: str, client_id: str, message: dict):
    """Handle different message types"""
    msg_type = message.get("type", "")
    
    # Broadcast general sync/playback actions
    if msg_type == "play":
        message["server_time"] = time.time() + 2
        await manager.broadcast_to_room(room_id, message)
        
    elif msg_type in ["pause", "seek"]:
        await manager.broadcast_to_room(room_id, message)
        
    elif msg_type == "set_audio":
        # Save to redis state and broadcast
        room_key = f"room:{room_id}"
        if manager.redis:
            await manager.redis.hset(room_key, "audio_url", message.get("url", ""))
        await manager.broadcast_to_room(room_id, message)
        
    elif msg_type == "sync":
        # Send sync response ONLY to the requesting client
        if room_id in manager.active_connections and client_id in manager.active_connections[room_id]:
            client_ws = manager.active_connections[room_id][client_id]
            try:
                await client_ws.send_json({
                    "type": "sync_reply",
                    "server_time": time.time()
                })
            except Exception as e:
                logger.error(f"Failed to sync client: {e}")
