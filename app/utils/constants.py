from enum import Enum


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT_UNJUSTIFIED = "absent_unjustified"
    ABSENT_JUSTIFIED = "absent_justified"


ATTENDANCE_STATUSES = [s.value for s in AttendanceStatus]


class AuditAction(str, Enum):
    ADDED = "added"
    EDITED = "edited"
    DELETED = "deleted"
    GROUP_CHANGED = "group_changed"
    PIN_CHANGED = "pin_changed"
    CREATED = "created"


class AuditEntity(str, Enum):
    ADMINISTRATOR = "administrator"
    SOLDIER = "soldier"
    GROUP = "group"
    LEADER = "leader"


class LoginAttemptType(str, Enum):
    ADMIN = "admin"
    LEADER = "leader"


class UserRole(str, Enum):
    ADMIN = "admin"
    LEADER = "leader"


ENTITY_TYPE_ADMIN = "administrator"
ENTITY_TYPE_LEADER = "leader"
ENTITY_TYPE_GROUP = "group"
ENTITY_TYPE_SOLDIER = "soldier"
ENTITY_TYPE_ATTENDANCE = "attendance_record"

ROLE_ADMIN = "admin"
ROLE_LEADER = "leader"

PAGE_SIZE_OPTIONS = [10, 25, 50, 100]

DATE_FORMAT = "%Y-%m-%d"
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
