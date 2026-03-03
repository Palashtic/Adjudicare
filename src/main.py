import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from src.db.database import init_db
from src.api.middleware.error_handler import ErrorHandlerMiddleware
from src.api.routes import claims, members, plans, providers, eob
from src.api.routes import analytics, authorizations, appeals, admin, search
from src.services.kafka_producer import start_producer, stop_producer
from src.services.kafka_consumer import start_consumer, stop_consumer

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(application: FastAPI):
    init_db()
    await start_producer()
    await start_consumer()
    yield
    await stop_consumer()
    await stop_producer()


app = FastAPI(
    title="Adjudicare API",
    version=settings.app_version,
    description=(
        "Enterprise-grade claims adjudication engine for US health insurance. "
        "Full pipeline: EDI ingestion, eligibility verification, NCCI edits, "
        "RBRVS/DRG pricing, benefit calculation, ML fraud detection, "
        "COB processing, prior authorization, appeals workflow, "
        "EOB/835 remittance generation, and real-time analytics."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(ErrorHandlerMiddleware)

# core claims processing
app.include_router(claims.router, prefix="/api/v1")
app.include_router(members.router, prefix="/api/v1")
app.include_router(plans.router, prefix="/api/v1")
app.include_router(providers.router, prefix="/api/v1")
app.include_router(eob.router, prefix="/api/v1")

# extended services
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(authorizations.router, prefix="/api/v1")
app.include_router(appeals.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")


@app.get("/health")
def health_check():
    return {"status": "healthy", "version": settings.app_version}


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "endpoints": {
            "claims": "/api/v1/claims",
            "members": "/api/v1/members",
            "plans": "/api/v1/plans",
            "providers": "/api/v1/providers",
            "eob": "/api/v1/eob",
            "analytics": "/api/v1/analytics",
            "authorizations": "/api/v1/authorizations",
            "appeals": "/api/v1/appeals",
            "admin": "/api/v1/admin",
            "search": "/api/v1/search",
        },
    }
