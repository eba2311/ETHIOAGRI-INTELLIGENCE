"""
Internationalization Service — Phase 15

Provides locale negotiation, translation retrieval, administrative string
management, and per-user language preference persistence.

The translation store is seeded idempotently from
``app.data.translations_seed`` so a fresh database is immediately usable.
"""

import logging
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.data.translations_seed import SUPPORTED_LANGUAGES, TRANSLATIONS
from app.exceptions import ResourceNotFoundError, ValidationError
from app.models.i18n import Language, Translation, UserLanguagePreference

logger = logging.getLogger(__name__)

DEFAULT_NAMESPACE = "ui"
SUPPORTED_CODES = {lang["code"] for lang in SUPPORTED_LANGUAGES}
DEFAULT_LOCALE = next(
    (lang["code"] for lang in SUPPORTED_LANGUAGES if lang.get("is_default")), "en"
)


# ---------------------------------------------------------------------------
# Accept-Language negotiation
# ---------------------------------------------------------------------------

def parse_accept_language(header: Optional[str]) -> List[Tuple[str, float]]:
    """
    Parse an HTTP ``Accept-Language`` header into ``(code, quality)`` pairs.

    Example: ``"am-ET,am;q=0.9,en;q=0.8"`` -> ``[("am",1.0),("am",0.9),("en",0.8)]``
    Entries are returned sorted by descending quality.
    """
    if not header:
        return []

    parsed: List[Tuple[str, float]] = []
    for part in header.split(","):
        part = part.strip()
        if not part:
            continue
        token = part.split(";")[0].strip().lower()
        quality = 1.0
        for param in part.split(";")[1:]:
            param = param.strip()
            if param.startswith("q="):
                try:
                    quality = float(param[2:])
                except ValueError:
                    quality = 0.0
        # Normalise regional variants (am-ET -> am)
        primary = token.split("-")[0]
        if primary and primary != "*":
            parsed.append((primary, quality))

    parsed.sort(key=lambda item: item[1], reverse=True)
    return parsed


def resolve_locale(header: Optional[str], default: str = DEFAULT_LOCALE) -> str:
    """Return the best supported locale for an Accept-Language header."""
    for code, _quality in parse_accept_language(header):
        if code in SUPPORTED_CODES:
            return code
    return default if default in SUPPORTED_CODES else DEFAULT_LOCALE


# ---------------------------------------------------------------------------
# Seeding
# ---------------------------------------------------------------------------

def seed_languages(db: Session, commit: bool = True) -> int:
    """Insert any missing language rows. Returns number created."""
    created = 0
    existing = {lang.code for lang in db.query(Language).all()}
    for meta in SUPPORTED_LANGUAGES:
        if meta["code"] in existing:
            continue
        db.add(
            Language(
                code=meta["code"],
                name=meta["name"],
                native_name=meta["native_name"],
                direction=meta.get("direction", "ltr"),
                is_active=True,
                is_default=meta.get("is_default", False),
                sort_order=meta.get("sort_order", 0),
            )
        )
        created += 1
    if created and commit:
        db.commit()
    return created


def seed_translations(db: Session, commit: bool = True) -> int:
    """Insert translations that do not yet exist. Returns number created."""
    created = 0
    lang_by_code = {lang.code: lang for lang in db.query(Language).all()}

    # Build a set of existing (language_id, namespace, key) triples.
    existing = {
        (t.language_id, t.namespace, t.key)
        for t in db.query(Translation.language_id, Translation.namespace, Translation.key).all()
    }

    for code, entries in TRANSLATIONS.items():
        language = lang_by_code.get(code)
        if not language:
            continue
        for key, value in entries.items():
            namespace = key.split(".", 1)[0] if "." in key else DEFAULT_NAMESPACE
            triple = (language.id, namespace, key)
            if triple in existing:
                continue
            db.add(
                Translation(
                    language_id=language.id,
                    namespace=namespace,
                    key=key,
                    value=value,
                )
            )
            created += 1

    if created and commit:
        db.commit()
    return created


def seed_all(db: Session, commit: bool = True) -> Dict[str, int]:
    """Seed languages then translations. Returns counts."""
    languages = seed_languages(db, commit=commit)
    translations = seed_translations(db, commit=commit)
    return {"languages": languages, "translations": translations}


# ---------------------------------------------------------------------------
# Language helpers
# ---------------------------------------------------------------------------

def list_languages(db: Session, active_only: bool = True) -> List[Language]:
    query = db.query(Language)
    if active_only:
        query = query.filter(Language.is_active.is_(True))
    return query.order_by(Language.sort_order.asc(), Language.code.asc()).all()


def get_language(db: Session, code: str) -> Language:
    language = db.query(Language).filter(Language.code == code).first()
    if not language:
        raise ResourceNotFoundError("Language", code)
    return language


def language_metadata(db: Session, code: str) -> Dict[str, object]:
    language = get_language(db, code)
    return {
        "code": language.code,
        "name": language.name,
        "native_name": language.native_name,
        "direction": language.direction,
    }


# ---------------------------------------------------------------------------
# Translation helpers
# ---------------------------------------------------------------------------

def get_translations(
    db: Session,
    locale: str,
    namespace: Optional[str] = None,
) -> Dict[str, Dict[str, str]]:
    """
    Return translations for a locale grouped by namespace.

    Falls back to the default locale for any namespace/key missing in the
    requested locale so the UI never renders an empty string.
    """
    language = get_language(db, locale)

    def _load(language_id: int) -> Dict[str, Dict[str, str]]:
        query = db.query(Translation).filter(Translation.language_id == language_id)
        if namespace:
            query = query.filter(Translation.namespace == namespace)
        result: Dict[str, Dict[str, str]] = {}
        for row in query.all():
            result.setdefault(row.namespace, {})[row.key] = row.value
        return result

    combined = _load(language.id)

    if language.code != DEFAULT_LOCALE:
        default_language = (
            db.query(Language).filter(Language.code == DEFAULT_LOCALE).first()
        )
        if default_language:
            fallback = _load(default_language.id)
            for ns, values in fallback.items():
                merged = combined.setdefault(ns, {})
                for key, value in values.items():
                    merged.setdefault(key, value)

    return combined


def get_flat_translations(db: Session, locale: str, namespace: Optional[str] = None) -> Dict[str, str]:
    """Return a flat ``{key: value}`` mapping for a locale."""
    grouped = get_translations(db, locale, namespace=namespace)
    flat: Dict[str, str] = {}
    for values in grouped.values():
        flat.update(values)
    return flat


def upsert_translation(
    db: Session,
    locale: str,
    key: str,
    value: str,
    namespace: Optional[str] = None,
    commit: bool = True,
) -> Translation:
    """Create or update a single translation string."""
    if not key or "." not in key:
        raise ValidationError("Translation key must be namespaced (e.g. 'nav.reports')", field="key")
    if not value:
        raise ValidationError("Translation value cannot be empty", field="value")

    language = get_language(db, locale)
    ns = namespace or key.split(".", 1)[0]

    row = (
        db.query(Translation)
        .filter(
            Translation.language_id == language.id,
            Translation.namespace == ns,
            Translation.key == key,
        )
        .first()
    )
    if row:
        row.value = value
    else:
        row = Translation(
            language_id=language.id, namespace=ns, key=key, value=value
        )
        db.add(row)

    if commit:
        db.commit()
        db.refresh(row)
    return row


def bulk_upsert(
    db: Session,
    locale: str,
    entries: Dict[str, str],
    namespace: Optional[str] = None,
) -> int:
    """Upsert many translation strings in one transaction."""
    for key, value in entries.items():
        upsert_translation(db, locale, key, value, namespace=namespace, commit=False)
    db.commit()
    return len(entries)


def translation_stats(db: Session) -> List[Dict[str, object]]:
    """Return per-language translation counts for admin dashboards."""
    stats = []
    for language in list_languages(db, active_only=False):
        count = (
            db.query(Translation)
            .filter(Translation.language_id == language.id)
            .count()
        )
        stats.append(
            {
                "code": language.code,
                "name": language.name,
                "native_name": language.native_name,
                "direction": language.direction,
                "is_active": language.is_active,
                "is_default": language.is_default,
                "translation_count": count,
            }
        )
    return stats


# ---------------------------------------------------------------------------
# User preference helpers
# ---------------------------------------------------------------------------

def get_user_preference(db: Session, user_id: int) -> str:
    pref = (
        db.query(UserLanguagePreference)
        .filter(UserLanguagePreference.user_id == user_id)
        .first()
    )
    return pref.language_code if pref else DEFAULT_LOCALE


def set_user_preference(
    db: Session, user_id: int, language_code: str, commit: bool = True
) -> UserLanguagePreference:
    if language_code not in SUPPORTED_CODES:
        raise ValidationError(
            f"Unsupported language '{language_code}'", field="language_code"
        )

    pref = (
        db.query(UserLanguagePreference)
        .filter(UserLanguagePreference.user_id == user_id)
        .first()
    )
    if pref:
        pref.language_code = language_code
    else:
        pref = UserLanguagePreference(user_id=user_id, language_code=language_code)
        db.add(pref)

    if commit:
        db.commit()
        db.refresh(pref)
    return pref
