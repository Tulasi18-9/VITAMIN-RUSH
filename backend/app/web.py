"""Production extras: serves the built website from the same address as the API, and adds security headers."""

from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import ROOT_DIR

DIST = ROOT_DIR / "frontend/dist"
HEADERS = {
    # Inline styles are allowed because the chart and animation libraries set them. Inline scripts are not.
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data: blob: https://images.openfoodfacts.org; style-src 'self' 'unsafe-inline'; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    ),
    "Strict-Transport-Security": "max-age=31536000",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


class SecurityHeaders:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.headers = [(k.lower().encode(), v.encode()) for k, v in HEADERS.items()]

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"] = [*message.get("headers", []), *self.headers]
            await send(message)
        await self.app(scope, receive, send_with_headers if scope["type"] == "http" else send)


class Website(StaticFiles):
    """Static files, with index.html for page addresses such as /tracking that only the browser knows."""

    def __init__(self, directory: Path) -> None:
        super().__init__(directory=directory, html=True)

    async def get_response(self, path: str, scope: Scope) -> Response:
        first = path.replace("\\", "/").split("/")[0]
        try:
            response = await super().get_response(path, scope)
        except HTTPException as error:
            if error.status_code != 404 or first in ("api", "assets"):
                raise
            response = await super().get_response("index.html", scope)
        # Built files have a new name whenever they change. The page itself must always be fresh.
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if first == "assets" else "no-cache"
        return response
