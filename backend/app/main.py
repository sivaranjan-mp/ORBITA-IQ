import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.limiter import limiter
from app.services.orbit_scheduler import init_scheduler, shutdown_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure all declared database models/tables exist in Postgres
    try:
        from app.db.session import engine, Base
        # Read-only verification of enum column types (no runtime DDL executed)
        from app.db.schema_check import verify_schema
        schema_status = await verify_schema(engine)
        logger.info(f"Startup schema verification completed: {schema_status}")
    except Exception as e:
        logger.warning(f"Database schema check notice on startup: {e}")

    init_scheduler()
    yield
    shutdown_scheduler()

app = FastAPI(
    title="Orbita-IQ & Conjunction Intelligence — Auth Service",
    version="1.0.0",
    description="Employee ID based authentication service (Admin / Operator roles) backed by Supabase Auth.",
    lifespan=lifespan,
)

app.state.limiter = limiter


def _cors_headers_for_request(request: Request) -> dict[str, str]:
    """Attach CORS headers on error/rate-limit responses raised outside CORSMiddleware."""
    origin = request.headers.get("origin")
    if not origin:
        return {}
    normalized = origin.rstrip("/")
    if "*" in settings.cors_origins:
        return {"Access-Control-Allow-Origin": origin, "Access-Control-Allow-Credentials": "true"}
    if normalized in settings.cors_origins or origin in settings.cors_origins:
        return {"Access-Control-Allow-Origin": origin, "Access-Control-Allow-Credentials": "true"}
    return {}


@app.exception_handler(RateLimitExceeded)
async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    response = _rate_limit_exceeded_handler(request, exc)
    for k, v in _cors_headers_for_request(request).items():
        response.headers[k] = v
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=3600,
)

app.include_router(api_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled exception during {request.method} {request.url}: {exc}")

    # Include CORS headers on unhandled 500 responses so the browser reads the status instead of masking it as CORS.
    headers = _cors_headers_for_request(request)

    # Never leak internals to the client.
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred."},
        headers=headers,
    )


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}
