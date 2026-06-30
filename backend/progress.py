from fastapi import WebSocket


class ProgressManager:
    def __init__(self) -> None:
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, analysis_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(analysis_id, []).append(websocket)

    async def disconnect(self, analysis_id: str, websocket: WebSocket) -> None:
        connections = self._connections.get(analysis_id, [])
        if websocket in connections:
            connections.remove(websocket)
        if not connections:
            self._connections.pop(analysis_id, None)

    async def send(self, analysis_id: str, message: str) -> None:
        payload = {"message": message}
        dead: list[WebSocket] = []
        for websocket in self._connections.get(analysis_id, []):
            try:
                await websocket.send_json(payload)
            except Exception:
                dead.append(websocket)
        for websocket in dead:
            await self.disconnect(analysis_id, websocket)
