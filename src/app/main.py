from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.logging_config import configure_logging
from app.routers.flow1 import router as flow1_router
from app.routers.flow2 import router as flow2_router
from app.routers.flow3 import router as flow3_router
from app.routers.avatar import router as avatar_router
from app.routers.faq import router as faq_router

# NOTE: simulation.py was moved to the CRM API (NestJS) under
# `apps/api/src/simulation` — endpoints now live at
# `POST /simulation/alert` and `GET /simulation/check` on the CRM API.

configure_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_settings()
    yield


app = FastAPI(title="Shinhan AI Advisor - Complete Integration", lifespan=lifespan)

# Allow CORS for the frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"detail": exc.errors()},
    )


@app.get("/health")
def health_check():
    """Health check endpoint for all services."""
    return {
        "status": "ok",
        "services": ["flow1", "flow2", "flow3", "flow4", "faq"],
        "message": "All services operational"
    }


# Include all routers (order matters for route matching)
app.include_router(flow1_router)
app.include_router(flow2_router)
app.include_router(flow3_router)
app.include_router(avatar_router)
app.include_router(faq_router)
