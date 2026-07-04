from enum import StrEnum

API_VERSION = "0.1.0"
API_PREFIX = "/api"


class UserRole(StrEnum):
    ADMIN = "admin"
    PROFESSOR = "professor"
    STUDENT = "student"


class OAuthProvider(StrEnum):
    GOOGLE = "google"
    APPLE = "apple"


class AttendanceStatus(StrEnum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"


class FeePaymentStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"


class NotificationType(StrEnum):
    MARK = "mark"
    ATTENDANCE = "attendance"
    FEE = "fee"
    ANNOUNCEMENT = "announcement"
    GENERAL = "general"
