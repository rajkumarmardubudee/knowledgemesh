from fastapi import APIRouter

from knowledgemesh.api.v1.routes.auth import router as auth_router
from knowledgemesh.api.v1.routes.code_intelligence import router as code_intelligence_router
from knowledgemesh.api.v1.routes.embeddings import router as embeddings_router
from knowledgemesh.api.v1.routes.health import router as health_router
from knowledgemesh.api.v1.routes.ingestion import router as ingestion_router
from knowledgemesh.api.v1.routes.retrieval import router as retrieval_router
from knowledgemesh.api.v1.routes.workflows import router as workflows_router


router = APIRouter()
router.include_router(auth_router, prefix="/auth", tags=["auth"])
router.include_router(
    code_intelligence_router,
    prefix="/code-intelligence",
    tags=["code-intelligence"],
)
router.include_router(embeddings_router, prefix="/embeddings", tags=["embeddings"])
router.include_router(health_router, tags=["health"])
router.include_router(ingestion_router, prefix="/ingestion", tags=["ingestion"])
router.include_router(retrieval_router, prefix="/retrieval", tags=["retrieval"])
router.include_router(workflows_router, prefix="/workflows", tags=["workflows"])
