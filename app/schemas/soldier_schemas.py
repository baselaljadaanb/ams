from dataclasses import dataclass
import uuid


@dataclass
class CreateSoldierRequest:
    full_name: str
    military_number: str
    group_id: uuid.UUID
    rank: str | None = None


@dataclass
class UpdateSoldierRequest:
    full_name: str
    rank: str | None = None


@dataclass
class TransferSoldierRequest:
    new_group_id: uuid.UUID


@dataclass
class SoldierResponse:
    id: uuid.UUID
    full_name: str
    military_number: str
    rank: str | None
    group_id: uuid.UUID
    group_name: str
    is_active: bool
