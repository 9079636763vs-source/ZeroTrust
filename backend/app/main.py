from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.auth import validate_auth_configuration
from backend.app.config import settings
from backend.app.database import init_db
from backend.app.middleware import RequestSizeLimitMiddleware
from backend.app.routers import (
    agents,
    auth,
    audit,
    broker,
    dashboard,
    evaluation,
    mcp,
    policies,
    tools,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    validate_auth_configuration()
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Inline Zero Trust Security Broker for Enterprise AI Agents "
        "(Techfest IIT Bombay x Zscaler ZeroTrust AI 2026-27)."
    ),
    lifespan=lifespan,
)

app.add_middleware(RequestSizeLimitMiddleware, max_bytes=1_048_576)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'self'")
    return response

app.include_router(agents.router)
app.include_router(tools.router)
app.include_router(broker.router)
app.include_router(policies.router)
app.include_router(audit.router)
app.include_router(dashboard.router)
app.include_router(evaluation.router)
app.include_router(mcp.router)
app.include_router(auth.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "ollama_enabled": settings.ollama_enabled,
        "adaptive_trust_enabled": settings.adaptive_trust_enabled,
    }


# Serve the built frontend (single-link deployment)
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        index_file = FRONTEND_DIST / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        return {"detail": "Frontend not built. Run `npm run build` in frontend/."}
