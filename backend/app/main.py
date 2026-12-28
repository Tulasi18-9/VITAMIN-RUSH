from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app import web
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    live = settings.environment == "production"
    # The API documentation is for development. Online, those addresses belong to the website.
    hidden = {"docs_url": None, "redoc_url": None, "openapi_url": None} if live else {}
    app = FastAPI(title=settings.app_name, version=settings.app_version, **hidden)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )
    register_error_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)
    if live:
        app.add_middleware(GZipMiddleware, minimum_size=1000)
        app.add_middleware(web.SecurityHeaders)
        if web.DIST.is_dir():
            app.mount("/", web.Website(web.DIST))  # last, so it never hides the API
    return app


app = create_app()
