from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from starlette.responses import JSONResponse
import json

from app.config import settings
from app.db import engine
from app.routers import auth, gmail, scans, accounts, spam, cleanup, dashboard, privacy, demo, services


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup:
    # - SQLite dev databases get tables from model metadata (Alembic targets PostgreSQL).
    # - Seed the services catalog so discovery/domain matching has data to work with.
    from sqlalchemy import select, func
    from app.db import SessionLocal
    from app.models.service import Service

    if engine.url.get_backend_name() == "sqlite":
        from app.db import Base
        import app.models  # noqa: F401 - ensure all models are registered
        Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        services_count = db.execute(select(func.count(Service.id))).scalar() or 0
        if services_count == 0:
            from app.seed import seed_services
            seeded = seed_services(db)
            if seeded:
                print(f"[startup] Seeded {seeded} services into the catalog")
    except Exception as exc:  # pragma: no cover - startup resilience
        print(f"[startup] Service catalog seeding skipped: {exc}")
    finally:
        db.close()

    yield
    # Shutdown: cleanup if needed


app = FastAPI(
    title=settings.APP_NAME,
    description="Backend API for DetachMe - digital footprint scanner and cleanup tool",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    redirect_slashes=False,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Response wrapper middleware - wraps all responses in { data: ... } format
# for frontend compatibility with ApiResponse<T> pattern
@app.middleware("http")
async def wrap_response_middleware(request: Request, call_next):
    response = await call_next(request)

    # Don't wrap docs, openapi, health, or 204 / error responses
    if request.url.path in ["/docs", "/redoc", "/openapi.json", "/health"]:
        return response
    if response.status_code >= 400 or response.status_code == 204:
        return response

    # Get the response body
    body = b""
    async for chunk in response.body_iterator:
        body += chunk

    # Try to parse as JSON and wrap
    try:
        original_data = json.loads(body)
        # Don't double-wrap if already wrapped
        if isinstance(original_data, dict) and "data" in original_data:
            wrapper_response = JSONResponse(original_data, status_code=response.status_code)
        else:
            wrapped_data = {"data": original_data}
            wrapper_response = JSONResponse(wrapped_data, status_code=response.status_code)
    except (json.JSONDecodeError, TypeError):
        wrapper_response = JSONResponse({"data": body.decode()}, status_code=response.status_code)

    return wrapper_response


# Register routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(gmail.router, prefix="/api/v1/gmail", tags=["GMail Connections"])
app.include_router(scans.router, prefix="/api/v1/scans", tags=["Scans"])
app.include_router(accounts.router, prefix="/api/v1/accounts", tags=["Accounts"])
app.include_router(spam.router, prefix="/api/v1/spam", tags=["Spam / Senders"])
app.include_router(cleanup.router, prefix="/api/v1/cleanup", tags=["Cleanup Activities"])
app.include_router(dashboard.router, prefix="/api/v1/dashboard", tags=["Dashboard"])
app.include_router(privacy.router, prefix="/api/v1/privacy", tags=["Privacy"])
app.include_router(demo.router, prefix="/api/v1/demo", tags=["Demo"])
app.include_router(services.router, prefix="/api/v1/services", tags=["Services"])


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check with a real database connectivity probe."""
    from sqlalchemy import text

    db_status = "unknown"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "unavailable"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "service": settings.APP_NAME,
        "database": db_status,
        "gmail_oauth_configured": settings.gmail_oauth_configured,
    }
