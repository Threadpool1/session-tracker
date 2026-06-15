from pydantic import BaseModel
from typing import Optional, TypeVar, Generic

T = TypeVar("T")


class PaginatedResponse(BaseModel):
    total: int
    page: int
    size: int
    items: list


class PaginationParams:
    def __init__(self, page: int = 1, size: int = 20):
        self.page = max(1, page)
        self.size = min(max(1, size), 100)

    @property
    def offset(self):
        return (self.page - 1) * self.size
