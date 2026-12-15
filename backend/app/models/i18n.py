"""
Internationalization (i18n) Models — Phase 15

Stores supported languages, DB-backed translation strings, and per-user
language preferences. Translation strings are managed administratively but
served ACL-free so the login screen can localize before authentication.
"""

from sqlalchemy import (
    Column, String, Integer, ForeignKey, Boolean, Text, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship

from app.database.base import BaseModel


class Language(BaseModel):
    """A supported UI language / locale."""

    __tablename__ = "language"

    code        = Column(String(10), unique=True, nullable=False, index=True)  # en, am, om, ti, ar
    name        = Column(String(100), nullable=False)                          # English
    native_name = Column(String(100), nullable=False)                          # አማርኛ
    direction   = Column(String(3), default="ltr", nullable=False)             # ltr | rtl
    is_active   = Column(Boolean, default=True, nullable=False)
    is_default  = Column(Boolean, default=False, nullable=False)
    sort_order  = Column(Integer, default=0, nullable=False)

    translations = relationship(
        "Translation", backref="language", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Language(code={self.code}, rtl={self.direction == 'rtl'})>"


class Translation(BaseModel):
    """A single translation string for a language."""

    __tablename__ = "translation"

    language_id = Column(
        Integer, ForeignKey("language.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    namespace = Column(String(50), default="ui", nullable=False, index=True)
    key       = Column(String(200), nullable=False, index=True)
    value     = Column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("language_id", "namespace", "key", name="uq_translation_lang_ns_key"),
        Index("ix_translation_lang_namespace", "language_id", "namespace"),
    )

    def __repr__(self) -> str:
        return f"<Translation({self.namespace}.{self.key})>"


class UserLanguagePreference(BaseModel):
    """Persisted language choice for a user (overrides Accept-Language)."""

    __tablename__ = "user_language_preference"

    user_id       = Column(
        Integer, ForeignKey("user.id", ondelete="CASCADE"),
        unique=True, nullable=False, index=True,
    )
    language_code = Column(String(10), nullable=False, default="en")

    def __repr__(self) -> str:
        return f"<UserLanguagePreference(user={self.user_id}, lang={self.language_code})>"
