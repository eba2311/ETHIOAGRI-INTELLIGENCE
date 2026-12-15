"""
User Model

Represents application users and accounts.
"""

from sqlalchemy import Column, String, Boolean, DateTime, Integer, ForeignKey, Table
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel

# Association table for user-role mapping (many-to-many)
user_roles = Table(
    "user_roles",
    BaseModel.metadata,
    Column("user_id", Integer, ForeignKey("user.id", ondelete="CASCADE")),
    Column("role_id", Integer, ForeignKey("role.id", ondelete="CASCADE")),
    Column("created_at", DateTime, default=datetime.utcnow),
)


class User(BaseModel):
    """User account model."""

    __tablename__ = "user"

    # Basic information
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    hashed_password = Column(String(255), nullable=False)

    # Account status
    is_active = Column(Boolean, default=False, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_locked = Column(Boolean, default=False, nullable=False)

    # Contact information
    phone_number = Column(String(20), nullable=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=True)

    # Last activity tracking
    last_login = Column(DateTime, nullable=True)
    last_password_change = Column(DateTime, nullable=True)
    last_activity = Column(DateTime, nullable=True)

    # Account creation and modification tracking
    created_by = Column(Integer, ForeignKey("user.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("user.id"), nullable=True)

    # Relationships
    roles = relationship(
        "Role",
        secondary=user_roles,
        backref="users",
        lazy="joined",
    )
    organization = relationship("Organization", back_populates="users")
    organization_assignments = relationship(
        "OrganizationAssignment",
        foreign_keys="OrganizationAssignment.user_id",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    created_by_user = relationship(
        "User",
        remote_side="User.id",
        foreign_keys=[created_by],
    )
    updated_by_user = relationship(
        "User",
        remote_side="User.id",
        foreign_keys=[updated_by],
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<User(id={self.id}, email={self.email}, is_active={self.is_active})>"

    @property
    def full_name(self) -> str:
        """Get full name."""
        return f"{self.first_name} {self.last_name}"

    @property
    def role_names(self) -> list:
        """Get list of role names for this user."""
        return [role.name for role in self.roles]

    def has_role(self, role_name: str) -> bool:
        """Check if user has a specific role."""
        return role_name in self.role_names

    def has_permission(self, permission_name: str) -> bool:
        """Check if user has a specific permission through any role."""
        for role in self.roles:
            if role.has_permission(permission_name):
                return True
        return False
