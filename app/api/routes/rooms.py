from fastapi import APIRouter, Request
import random
import string
import qrcode
from io import BytesIO
import base64
from ...models.schemas import RoomResponse

router = APIRouter()

def generate_room_id(length=6):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def create_qr_base64(data: str) -> str:
    qr = qrcode.make(data)
    buffered = BytesIO()
    qr.save(buffered, format="PNG")
    img_base64 = base64.b64encode(buffered.getvalue()).decode()
    return f"data:image/png;base64,{img_base64}"

@router.post("/create-room", response_model=RoomResponse)
async def create_room(request: Request):
    room_id = generate_room_id()
    host_url = str(request.base_url) + f"host?room={room_id}"
    client_url = str(request.base_url) + f"client?room={room_id}"
    qr_base64 = create_qr_base64(client_url)
    
    return RoomResponse(
        room_id=room_id,
        host_url=host_url,
        client_url=client_url,
        qr_code=qr_base64
    )
