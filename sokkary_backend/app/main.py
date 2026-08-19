from contextlib import asynccontextmanager
import logging
import sys
import time
import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import ValidationError

from app.database import Base, engine
from app.config import settings
from app.routers import auth, patients, chat, doctor, caregiver, judge, tracking, admin, dashboard
from app.services.rag_singleton import get_rag_provider_singleton

# Configure structured logging
# Use console logging for cloud deployment
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

log_handlers = [logging.StreamHandler(sys.stdout)]
if os.getenv("ENVIRONMENT") != "production":
    log_handlers.append(logging.FileHandler("backend.log", encoding="utf-8"))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    handlers=log_handlers
)
logger = logging.getLogger(__name__)

# Dev convenience: create tables on startup. Swap for Alembic migrations
# before anything resembling a real deployment.
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize the RAG provider singleton on startup.
    This ensures SentenceTransformer and ChromaDB are loaded only once.
    """
    logger.info("Initializing RAG provider on startup...")
    try:
        get_rag_provider_singleton()
        logger.info("RAG provider initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize RAG provider: {e}")
        raise
    yield
    # Cleanup if needed
    logger.info("Shutting down...")


app = FastAPI(
    title=settings.app_name,
    description="Clinical RAG backend for diabetes management — WHO/NICE grounded, "
                "citation-first, never a personalized dosage calculator.",
    version="0.1.0",
    lifespan=lifespan,
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error_type": type(exc).__name__,
            "message": str(exc)
        }
    )


# Validation error handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"Validation error: {exc}")
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation error",
            "errors": exc.errors()
        }
    )


# HTTP exception handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(f"HTTP exception: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail
        }
    )


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    logger.info(f"Request: {request.method} {request.url.path}")
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        logger.info(f"Response: {response.status_code} - {process_time:.3f}s")
        return response
    except Exception as e:
        process_time = time.time() - start_time
        logger.error(f"Request failed after {process_time:.3f}s: {e}")
        raise


# Configure CORS based on environment
# Parse CORS origins from environment variable (comma-separated)
cors_origins = settings.cors_origins.split(",") if settings.cors_origins else ["http://localhost:5173", "http://localhost:3000"]
# In production, add the Cloudflare Pages domain
if settings.environment == "production":
    cors_origins.append(os.getenv("CLOUDFLARE_PAGES_DOMAIN", "https://your-domain.pages.dev"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add GZip compression for responses
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response

app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(chat.router)
app.include_router(doctor.router)
app.include_router(caregiver.router)
app.include_router(judge.router)
app.include_router(tracking.router)
app.include_router(admin.router)
app.include_router(dashboard.router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": "0.1.0"
    }


@app.get("/readiness")
def readiness():
    """Readiness endpoint to check if the service is ready to handle requests."""
    try:
        # Check database connection
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        
        # Check RAG provider
        rag_provider = get_rag_provider_singleton()
        if rag_provider is None:
            return {
                "status": "not_ready",
                "service": settings.app_name,
                "version": "0.1.0",
                "checks": {
                    "database": "ok",
                    "rag_provider": "failed"
                }
            }
        
        return {
            "status": "ready",
            "service": settings.app_name,
            "version": "0.1.0",
            "checks": {
                "database": "ok",
                "rag_provider": "ok"
            }
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return {
            "status": "not_ready",
            "service": settings.app_name,
            "version": "0.1.0",
            "error": str(e)
        }
