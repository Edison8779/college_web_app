"""Seed database with roles, demo users, and sample data."""

import asyncio
import sys
from datetime import date

from sqlalchemy import select

from app.core.constants import UserRole
from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.course import Course, Enrollment
from app.models.department import Department
from app.models.fee import FeeStructure
from app.models.professor import ProfessorProfile
from app.models.student import StudentProfile
from app.models.user import Role, User

ADMIN_PASSWORD = "Admin@123"
PROFESSOR_PASSWORD = "Prof@123"
STUDENT_PASSWORD = "Student@123"

DEMO_USERS = [
    ("admin@college.edu", ADMIN_PASSWORD, UserRole.ADMIN),
    ("professor@college.edu", PROFESSOR_PASSWORD, UserRole.PROFESSOR),
    ("student@college.edu", STUDENT_PASSWORD, UserRole.STUDENT),
]


async def reset_demo_passwords(db) -> bool:
    """Re-hash demo account passwords (fixes login after hash algorithm changes)."""
    updated = False
    roles_result = await db.execute(select(Role))
    roles_by_name = {r.name: r.id for r in roles_result.scalars()}

    for email, password, role in DEMO_USERS:
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None:
            continue
        user.password_hash = hash_password(password)
        if role.value in roles_by_name:
            user.role_id = roles_by_name[role.value]
        user.is_active = True
        updated = True

    if updated:
        await db.commit()
        print("Demo passwords reset.")
        for email, password, _ in DEMO_USERS:
            print(f"  {email} / {password}")
    return updated


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        existing = await db.execute(select(Role).limit(1))
        if existing.scalar_one_or_none():
            if await reset_demo_passwords(db):
                return
            print("Database already seeded, skipping.")
            print("Run: uv run python scripts/seed.py --reset-passwords")
            return

        roles = {
            UserRole.ADMIN: Role(id=1, name=UserRole.ADMIN),
            UserRole.PROFESSOR: Role(id=2, name=UserRole.PROFESSOR),
            UserRole.STUDENT: Role(id=3, name=UserRole.STUDENT),
        }
        db.add_all(roles.values())

        dept = Department(name="Computer Science", code="CSE")
        db.add(dept)
        await db.flush()

        admin = User(
            email="admin@college.edu",
            password_hash=hash_password(ADMIN_PASSWORD),
            role_id=roles[UserRole.ADMIN].id,
            department_id=dept.id,
        )
        professor_user = User(
            email="professor@college.edu",
            password_hash=hash_password(PROFESSOR_PASSWORD),
            role_id=roles[UserRole.PROFESSOR].id,
            department_id=dept.id,
        )
        student_user = User(
            email="student@college.edu",
            password_hash=hash_password(STUDENT_PASSWORD),
            role_id=roles[UserRole.STUDENT].id,
            department_id=dept.id,
        )
        db.add_all([admin, professor_user, student_user])
        await db.flush()

        prof_profile = ProfessorProfile(user_id=professor_user.id, employee_id="EMP001")
        student_profile = StudentProfile(
            user_id=student_user.id, roll_number="CS2024001", semester=3
        )
        db.add_all([prof_profile, student_profile])
        await db.flush()

        course = Course(
            department_id=dept.id,
            professor_id=prof_profile.id,
            name="Data Structures",
            code="CS201",
            semester=3,
        )
        db.add(course)
        await db.flush()

        enrollment = Enrollment(
            student_id=student_profile.id,
            course_id=course.id,
            academic_year="2025-26",
        )
        db.add(enrollment)

        fee = FeeStructure(
            department_id=dept.id,
            semester=3,
            amount=25000.00,
            description="Semester 3 Tuition Fee",
            due_date=date(2026, 8, 31),
            academic_year="2025-26",
        )
        db.add(fee)

        await db.commit()
        print("Seed complete.")
        print(f"  Admin:    admin@college.edu / {ADMIN_PASSWORD}")
        print(f"  Professor: professor@college.edu / {PROFESSOR_PASSWORD}")
        print(f"  Student:  student@college.edu / {STUDENT_PASSWORD}")


async def main() -> None:
    if "--reset-passwords" in sys.argv:
        async with AsyncSessionLocal() as db:
            if not await reset_demo_passwords(db):
                print("No demo users found. Run full seed first.")
        return
    await seed()


if __name__ == "__main__":
    asyncio.run(main())
