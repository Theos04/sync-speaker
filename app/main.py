import logging
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.room_manager import manager

from app.api.routes import rooms
from app.api.websocket import router as ws_router

logger = setup_logging()

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

# Mount static files (now in app directory natively as it moved)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

templates = Jinja2Templates(directory="app/templates")

@app.on_event("startup")
async def startup_event():
    # Initialize redis pool from core
    await manager.init_redis()
    logger.info("Server started, Redis connection pool initialized.")

app.include_router(rooms.router)
app.include_router(ws_router)

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/host", response_class=HTMLResponse)
async def host_page(request: Request, room: str):
    # Could check manager to verify if room exists here first, but let host initialize
    return templates.TemplateResponse("host.html", {"request": request, "room_id": room})

@app.get("/client", response_class=HTMLResponse)
async def client_page(request: Request, room: str):
    return templates.TemplateResponse("client.html", {"request": request, "room_id": room})
