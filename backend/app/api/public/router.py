from fastapi import APIRouter

from app.api.public import auth, health, webhooks

router = APIRouter()
router.include_router(health.router)
router.include_router(auth.router)
router.include_router(webhooks.router)
