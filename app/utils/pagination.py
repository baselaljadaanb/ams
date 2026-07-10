from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Pagination:
    items: list
    total: int
    page: int
    per_page: int

    @property
    def total_pages(self) -> int:
        return max(1, math.ceil(self.total / self.per_page))

    @property
    def has_prev(self) -> bool:
        return self.page > 1

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def prev_page(self) -> int:
        return self.page - 1 if self.has_prev else 1

    @property
    def next_page(self) -> int:
        return self.page + 1 if self.has_next else self.total_pages

    @property
    def pages(self) -> list[int]:
        window = 5
        start = max(1, self.page - window)
        end = min(self.total_pages, self.page + window)
        return list(range(start, end + 1))
