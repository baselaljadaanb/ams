from dataclasses import dataclass
import uuid


@dataclass
class CreateGroupRequest:
    name: str


@dataclass
class UpdateGroupRequest:
    name: str


@dataclass
class GroupResponse:
    id: uuid.UUID
    name: str
    is_active: bool
    soldier_count: int
