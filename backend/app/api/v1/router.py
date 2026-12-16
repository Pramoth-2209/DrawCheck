"""API v1 router."""

from fastapi import APIRouter

from app.api.v1 import drawings, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(drawings.router)
