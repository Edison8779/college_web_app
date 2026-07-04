from app.models.attendance import Attendance
from app.models.course import Course, Enrollment
from app.models.department import Department
from app.models.fee import FeePayment, FeeStructure
from app.models.mark import Mark
from app.models.notification import FCMDeviceToken, Notification
from app.models.professor import ProfessorProfile
from app.models.student import StudentProfile
from app.models.user import OAuthAccount, RefreshToken, Role, User

__all__ = [
    "Attendance",
    "Course",
    "Department",
    "Enrollment",
    "FCMDeviceToken",
    "FeePayment",
    "FeeStructure",
    "Mark",
    "Notification",
    "OAuthAccount",
    "ProfessorProfile",
    "RefreshToken",
    "Role",
    "StudentProfile",
    "User",
]
