"""
Pagination Utilities

Helpers for implementing pagination in list endpoints.
"""

from typing import Generic, TypeVar, List, Optional
from pydantic import BaseModel, Field

from app.utils.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, MIN_PAGE_SIZE

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Standard pagination query parameters."""

    skip: int = Field(default=0, ge=0, description="Number of items to skip")
    limit: int = Field(default=DEFAULT_PAGE_SIZE, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE, description="Number of items to return")
    sort_by: Optional[str] = Field(default=None, description="Field to sort by")
    sort_order: str = Field(default="asc", pattern="^(asc|desc)$", description="Sort order (asc or desc)")

    @property
    def offset(self) -> int:
        """Get offset value for database queries."""
        return self.skip


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper."""

    items: List[T] = Field(description="List of items")
    total: int = Field(description="Total number of items")
    skip: int = Field(description="Number of items skipped")
    limit: int = Field(description="Number of items returned")
    has_more: bool = Field(description="Whether there are more items")

    @property
    def page(self) -> int:
        """Calculate current page number."""
        return (self.skip // self.limit) + 1 if self.limit > 0 else 1

    @property
    def pages(self) -> int:
        """Calculate total number of pages."""
        return (self.total + self.limit - 1) // self.limit if self.limit > 0 else 1


def calculate_pagination(
    total: int,
    skip: int,
    limit: int,
) -> dict:
    """
    Calculate pagination metadata.

    Args:
        total: Total number of items
        skip: Number of items skipped
        limit: Number of items returned

    Returns:
        dict: Pagination metadata
    """
    page = (skip // limit) + 1 if limit > 0 else 1
    pages = (total + limit - 1) // limit if limit > 0 else 1
    has_more = (skip + limit) < total

    return {
        "page": page,
        "pages": pages,
        "skip": skip,
        "limit": limit,
        "total": total,
        "has_more": has_more,
    }
