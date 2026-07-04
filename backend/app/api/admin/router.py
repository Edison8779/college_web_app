from fastapi import APIRouter

from app.api.admin import courses, departments, fees, users

router = APIRouter(tags=["admin"])
router.include_router(users.router)
router.include_router(departments.router)
router.include_router(courses.router)
router.include_router(fees.router)