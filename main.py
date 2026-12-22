import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from datetime import datetime

app = FastAPI()


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, username: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[username] = websocket

    def disconnect(self, username: str):
        self.active_connections.pop(username, None)

    async def broadcast(self, message: dict):
        dead = []
        for username, ws in list(self.active_connections.items()):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(username)
        for username in dead:
            self.disconnect(username)


manager = ConnectionManager()


@app.websocket("/ws/{username}")
async def websocket_endpoint(websocket: WebSocket, username: str):
    await manager.connect(username, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            message = {
                "type": "message",
                "username": username,
                "text": data.get("text", ""),
                "timestamp": datetime.now().isoformat(),
            }
            await manager.broadcast(message)
    except WebSocketDisconnect:
        manager.disconnect(username)
    except Exception:
        manager.disconnect(username)