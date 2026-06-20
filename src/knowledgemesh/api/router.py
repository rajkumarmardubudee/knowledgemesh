from fastapi import APIRouter

from knowledgemesh.api.v1.router import router as v1_router
from knowledgemesh.core.config import get_settings


api_router = APIRouter()
api_router.include_router(v1_router, prefix=get_settings().api_v1_prefix)
