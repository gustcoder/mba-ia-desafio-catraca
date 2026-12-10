from fastapi import FastAPI

from app.api.errors import install_error_handlers
from app.api.routers import auth, health, me, organizer_events, partner, public_events


def create_app() -> FastAPI:
    app = FastAPI(title="Catraca API", version="0.1.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
    install_error_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(organizer_events.router)
    app.include_router(public_events.router)
    app.include_router(me.router)
    app.include_router(partner.router)
    return app


app = create_app()
