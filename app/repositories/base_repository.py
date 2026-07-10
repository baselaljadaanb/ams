from __future__ import annotations

import uuid
from typing import Any, Generic, TypeVar

from sqlalchemy import func
from sqlalchemy.orm import Session

M = TypeVar("M")


class BaseRepository(Generic[M]):
    def __init__(self, session: Session, model_class: type[M]) -> None:
        self.session = session
        self.model_class = model_class

    def get_by_id(self, entity_id: uuid.UUID) -> M | None:
        return self.session.get(self.model_class, entity_id)

    def list_all(
        self,
        sort_by: str | None = None,
        sort_order: str = "desc",
        offset: int = 0,
        limit: int = 100,
    ) -> list[M]:
        query = self.session.query(self.model_class)
        if sort_by and hasattr(self.model_class, sort_by):
            sort_col = getattr(self.model_class, sort_by)
            query = query.order_by(sort_col.desc() if sort_order == "desc" else sort_col.asc())
        else:
            query = query.order_by(self.model_class.created_at.desc())
        return query.offset(offset).limit(limit).all()

    def count_all(self) -> int:
        return self.session.query(func.count(self.model_class.id)).scalar() or 0

    def create(self, **kwargs: Any) -> M:
        instance = self.model_class(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def update(self, entity_id: uuid.UUID, **kwargs: Any) -> M | None:
        instance = self.get_by_id(entity_id)
        if instance is None:
            return None
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        self.session.flush()
        return instance

    def delete(self, entity_id: uuid.UUID) -> bool:
        instance = self.get_by_id(entity_id)
        if instance is None:
            return False
        self.session.delete(instance)
        self.session.flush()
        return True

    def exists(self, **kwargs: Any) -> bool:
        return self.session.query(
            self.session.query(self.model_class).filter_by(**kwargs).exists()
        ).scalar()
