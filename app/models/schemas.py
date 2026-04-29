from pydantic import BaseModel
from typing import Optional, List

# Add Pydantic schemas for API requests and responses here
class RoomResponse(BaseModel):
    room_id: str
    host_url: str
    client_url: str
    qr_code: str
