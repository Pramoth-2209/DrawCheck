"""API v1 router."""

from fastapi import APIRouter

from app.api.v1 import calibration, captures, dimensions, drawings, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(drawings.router)
api_router.include_router(dimensions.router)
api_router.include_router(captures.router)
api_router.include_router(calibration.router)
