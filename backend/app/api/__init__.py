from fastapi import APIRouter

from app.api import carparks, meta, trips

api_router = APIRouter(prefix="/api")
api_router.include_router(meta.router)
api_router.include_router(carparks.router)
api_router.include_router(trips.router)
