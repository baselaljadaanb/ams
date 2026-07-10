from dataclasses import dataclass
import uuid
from datetime import date


@dataclass
class RecordAttendanceRequest:
    soldier_id: uuid.UUID
    status: str
    date_recorded: date
    justification: str | None = None


@dataclass
class UpdateAttendanceRequest:
    status: str
    justification: str | None = None


@dataclass
class AttendanceResponse:
    id: uuid.UUID
    soldier_id: uuid.UUID
    soldier_name: str
    group_id_snapshot: uuid.UUID
    group_name_snapshot: str
    status: str
    date_recorded: date
    justification: str | None
    recorded_by_role: str
