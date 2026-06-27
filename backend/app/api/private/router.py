from fastapi import APIRouter

from app.api.private.professor.router import router as professor_router
from app.api.private.student.router import router as student_router

router = APIRouter()
router.include_router(student_router, prefix="/student")
router.include_router(professor_router, prefix="/professor")
