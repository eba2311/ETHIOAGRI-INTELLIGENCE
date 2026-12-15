"""
Role and Permission Models

Implements role-based access control (RBAC) with granular permissions.
"""

from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Table, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel

# Association table for role-permission mapping (many-to-many)
role_permissions = Table(
    "role_permissions",
    BaseModel.metadata,
    Column("role_id", Integer, ForeignKey("role.id", ondelete="CASCADE")),
    Column("permission_id", Integer, ForeignKey("permission.id", ondelete="CASCADE")),
    Column("created_at", DateTime, default=datetime.utcnow),
    UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),
)


class Role(BaseModel):
    """Role model for RBAC."""

    __tablename__ = "role"

    # Basic information
    name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(500), nullable=True)

    # Role metadata
    is_system_role = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    permissions = relationship(
        "Permission",
        secondary=role_permissions,
        backref="roles",
        lazy="joined",
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<Role(id={self.id}, name={self.name})>"

    @property
    def permission_names(self) -> list:
        """Get list of permission names for this role."""
        return [perm.name for perm in self.permissions]

    def has_permission(self, permission_name: str) -> bool:
        """Check if role has a specific permission."""
        return permission_name in self.permission_names

    def add_permission(self, permission: "Permission"):
        """Add a permission to this role."""
        if permission not in self.permissions:
            self.permissions.append(permission)

    def remove_permission(self, permission: "Permission"):
        """Remove a permission from this role."""
        if permission in self.permissions:
            self.permissions.remove(permission)


class Permission(BaseModel):
    """Permission model for fine-grained access control."""

    __tablename__ = "permission"

    # Basic information
    name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(500), nullable=True)
    code = Column(String(50), unique=True, index=True, nullable=True)

    # Permission categorization
    category = Column(String(50), nullable=True)  # e.g., "user", "data", "forecast", "admin"
    action = Column(String(50), nullable=True)  # e.g., "read", "create", "update", "delete"

    # Permission metadata
    requires_approval = Column(Boolean, default=False, nullable=False)
    is_system_permission = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    # Documentation
    documentation = Column(Text, nullable=True)

    def __repr__(self) -> str:
        """String representation."""
        return f"<Permission(id={self.id}, code={self.code})>"

    @property
    def full_code(self) -> str:
        """Get full permission code (category:action)."""
        return f"{self.category}:{self.action}"


# ==================== ORGANIZATIONAL ASSIGNMENT ====================

class OrganizationAssignment(BaseModel):
    """
    Maps users to organizational units for scope-based filtering.

    Enables different users to see different data based on their
    organizational level (national, regional, zonal, district).
    """

    __tablename__ = "organization_assignment"

    # Relationships
    user_id = Column(Integer, ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    scope_type = Column(String(50), nullable=False)  # "NATIONAL", "REGIONAL", "ZONAL", "DISTRICT"
    scope_id = Column(Integer, nullable=True)  # ID of the geographic unit

    # Metadata
    is_primary = Column(Boolean, default=False, nullable=False)  # Primary assignment
    created_by = Column(Integer, ForeignKey("user.id"), nullable=False)

    # Relationships
    user = relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="organization_assignments",
    )
    created_by_user = relationship(
        "User",
        foreign_keys=[created_by],
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<OrganizationAssignment(user_id={self.user_id}, scope={self.scope_type})>"
