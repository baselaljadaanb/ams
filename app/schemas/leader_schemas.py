from dataclasses import dataclass
import uuid


@dataclass
class CreateLeaderRequest:
    full_name: str
    pin: str
    group_id: uuid.UUID


@dataclass
class UpdateLeaderRequest:
    full_name: str


@dataclass
class ChangePinRequest:
    current_pin: str
    new_pin: str
    confirm_pin: str


@dataclass
class LeaderResponse:
    id: uuid.UUID
    full_name: str
    group_id: uuid.UUID
    group_name: str
    is_active: bool
