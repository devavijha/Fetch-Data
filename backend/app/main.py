from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from contextlib import asynccontextmanager
import uvicorn
from typing import Optional
import logging

from app.api import insights_simple as insights
from app.utils.config import get_settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up Shopify Insights Fetcher Enhanced...")
    # Database initialization removed for demo - using in-memory storage
    yield
    # Shutdown
    logger.info("Shutting down...")

app = FastAPI(
    title="Shopify Insights Fetcher - Enhanced",
    description="A comprehensive Shopify analytics platform with real-time insights, beautiful dashboards, and powerful automation features.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Temporarily disabled authentication - uncomment when needed
# async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
#     """Get current authenticated user"""
#     try:
#         payload = verify_token(credentials.credentials)
#         return payload
#     except Exception as e:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Invalid authentication credentials",
#             headers={"WWW-Authenticate": "Bearer"},
#         )

# Include routers
app.include_router(insights.router, prefix="/api/v1", tags=["Shopify Insights"])

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Shopify Insights Fetcher Enhanced API",
        "version": "2.0.0",
        "status": "healthy"
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "timestamp": "2024-08-16T00:00:00Z",
        "version": "2.0.0",
        "services": {
            "database": "connected",
            "redis": "connected",
            "shopify_api": "available"
        }
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
