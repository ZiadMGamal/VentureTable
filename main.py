"""VentureTable - Main application entry point."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.api.schemas import ProblemDetails
from app.api.error_handlers import add_error_handlers
from app.api.routers import auth, ventures, analysis, chat, plans, admin
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
from app.infrastructure.repositories.postgis_repo import PostGISRepository
from app.infrastructure.connectors.registry import get_registry
from scripts.seed_db import main as seed_main


# Global repository instance
_repository: Optional[SQLiteRepository] = None


def get_repository() -> SQLiteRepository:
    """Get the global repository instance."""
    global _repository
    if _repository is None:
        db_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///venturetable.db")
        _repository = SQLiteRepository(db_url)
    return _repository


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown."""
    global _repository

    # Startup
    db_backend = os.getenv("DB_BACKEND", "sqlite")
    db_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///venturetable.db")

    if db_backend == "postgis":
        try:
            _repository = PostGISRepository(db_url)
        except NotImplementedError:
            print("PostGIS not implemented, falling back to SQLite")
            _repository = SQLiteRepository(db_url.replace("postgresql", "sqlite+aiosqlite"))
    else:
        _repository = SQLiteRepository(db_url)

    # Initialize database
    await _repository.init_db()

    # Auto-seed if database is empty
    counts = await _repository.get_table_counts()
    if counts.get("Competitor", 0) == 0:
        print("Database empty, loading seed data...")
        await seed_main()

    # Ensure demo user exists
    from app.api.auth import ensure_demo_user
    await ensure_demo_user(_repository)

    print(f"VentureTable started with {db_backend} backend")
    print(f"Database: {db_url}")

    yield

    # Shutdown
    if _repository:
        await _repository.close()


app = FastAPI(
    title="VentureTable API",
    description="AI Restaurant Launch Advisor - NYC Open Data Backed",
    version="1.0.0",
    lifespan=lifespan
)

# Add error handlers
add_error_handlers(app)

# Include routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(ventures.router, prefix="/api/v1")
app.include_router(analysis.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(plans.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    repo = get_repository()
    counts = await repo.get_table_counts()
    return {
        "status": "ok",
        "db_backend": os.getenv("DB_BACKEND", "sqlite"),
        "llm_mode": os.getenv("LLM_MODE", "mock"),
        "table_counts": counts
    }


# Serve static frontend (build output)
frontend_dir = Path(__file__).parent / "frontend" / "dist"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)