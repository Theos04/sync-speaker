import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.room_manager import manager
import fakeredis

# Override init_redis to inject FakeAsyncRedis so tests won't hit a real server
async def dummy_init():
    manager.redis = fakeredis.FakeAsyncRedis(decode_responses=True)

manager.init_redis = dummy_init

def test_websocket_connection():
    with TestClient(app) as client:
        with client.websocket_connect("/ws/testroom/host") as websocket:
            data = websocket.receive_json()
            assert data["type"] == "connection_established"
            assert data["role"] == "host"
            
            # Connect client
            with client.websocket_connect("/ws/testroom/client") as client_ws:
                client_data = client_ws.receive_json()
                assert client_data["type"] == "connection_established"
                
                # Host sends broadcast
                websocket.send_json({"type": "pause", "timestamp": 105})
                
                # Client should receive broadcast
                client_msg = client_ws.receive_json()
                assert client_msg["type"] == "pause"
