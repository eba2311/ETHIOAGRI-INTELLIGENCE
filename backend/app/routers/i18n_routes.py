"""
Internationalization Routes — Phase 15

Public (pre-auth) endpoints for locale discovery and translation bundles,
plus authenticated/admin endpoints for managing strings and user preferences.

Mounted under ``/api/v1/i18n``.
"""

import logging
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth import verify_token
from app.services import i18n_service
from app.services.i18n_service import (
    DEFAULT_LOCALE,
    get_flat_translations,
    get_translations,
    list_languages,
    resolve_locale,
    set_user_preference,
    translation_stats,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/i18n", tags=["Internationalization"])


# ==================== SCHEMAS ====================

class LanguageResponse(BaseModel):
    code: str
    name: str
    native_name: str
    direction: str
    is_active: bool = True
    is_default: bool = False

    class Config:
        from_attributes = True


class TranslationBundleResponse(BaseModel):
    locale: str
    direction: str
    default_locale: str
    translations: Dict[str, str]


class UpsertTranslationRequest(BaseModel):
    locale: str = Field(..., description="Target locale code, e.g. 'am'")
    key: str = Field(..., description="Namespaced key, e.g. 'nav.reports'")
    value: str = Field(..., description="Translated text")
    namespace: Optional[str] = Field(None, description="Optional namespace override")


class BulkUpsertRequest(BaseModel):
    locale: str
    namespace: Optional[str] = None
    entries: Dict[str, str] = Field(..., description="Map of key -> translated text")


class PreferenceRequest(BaseModel):
    language_code: str = Field(..., description="One of the supported locale codes")


class PreferenceResponse(BaseModel):
    user_id: int
    language_code: str


# ==================== PUBLIC ====================

@router.get(
    "/languages",
    response_model=List[LanguageResponse],
    summary="List supported languages",
)
async def get_languages(
    active_only: bool = Query(True),
    db: Session = Depends(get_db),
) -> List[LanguageResponse]:
    if db.query(i18n_service.Language).count() == 0:
        i18n_service.seed_all(db)
    return [LanguageResponse.model_validate(lang) for lang in list_languages(db, active_only=active_only)]


@router.get(
    "/translations",
    response_model=TranslationBundleResponse,
    summary="Get translation bundle for a locale",
)
async def get_bundle(
    request: Request,
    locale: Optional[str] = Query(None, description="Locale code; defaults to negotiated locale"),
    namespace: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> TranslationBundleResponse:
    if db.query(i18n_service.Language).count() == 0:
        i18n_service.seed_all(db)

    chosen = resolve_locale(locale) if locale else getattr(request.state, "locale", DEFAULT_LOCALE)
    flat = get_flat_translations(db, chosen, namespace=namespace)
    return TranslationBundleResponse(
        locale=chosen,
        direction="rtl" if chosen == "ar" else "ltr",
        default_locale=DEFAULT_LOCALE,
        translations=flat,
    )


@router.get(
    "/translations/{locale}",
    response_model=TranslationBundleResponse,
    summary="Get translation bundle for a specific locale",
)
async def get_bundle_for_locale(
    locale: str,
    namespace: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> TranslationBundleResponse:
    if db.query(i18n_service.Language).count() == 0:
        i18n_service.seed_all(db)

    grouped = get_translations(db, locale, namespace=namespace)
    flat: Dict[str, str] = {}
    for values in grouped.values():
        flat.update(values)
    return TranslationBundleResponse(
        locale=locale,
        direction="rtl" if locale == "ar" else "ltr",
        default_locale=DEFAULT_LOCALE,
        translations=flat,
    )


@router.get(
    "/context",
    summary="Resolve locale from Accept-Language and return bundle",
)
async def get_context(
    request: Request,
    db: Session = Depends(get_db),
) -> Dict[str, object]:
    if db.query(i18n_service.Language).count() == 0:
        i18n_service.seed_all(db)

    locale = getattr(request.state, "locale", DEFAULT_LOCALE)
    return {
        "locale": locale,
        "direction": "rtl" if locale == "ar" else "ltr",
        "default_locale": DEFAULT_LOCALE,
        "translations": get_flat_translations(db, locale),
    }


# ==================== AUTHENTICATED USER ====================

@router.get(
    "/preference",
    response_model=PreferenceResponse,
    summary="Get current user's language preference",
)
async def get_preference(
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
) -> PreferenceResponse:
    code = i18n_service.get_user_preference(db, current_user["user_id"])
    return PreferenceResponse(user_id=current_user["user_id"], language_code=code)


@router.put(
    "/preference",
    response_model=PreferenceResponse,
    summary="Set current user's language preference",
)
async def update_preference(
    payload: PreferenceRequest,
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
) -> PreferenceResponse:
    pref = set_user_preference(db, current_user["user_id"], payload.language_code)
    return PreferenceResponse(user_id=pref.user_id, language_code=pref.language_code)


# ==================== ADMIN ====================

@router.get(
    "/stats",
    summary="Translation coverage per language (admin)",
)
async def get_stats(
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
) -> List[Dict[str, object]]:
    return translation_stats(db)


@router.post(
    "/seed",
    summary="Seed missing languages and translations (admin)",
)
async def seed(
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
) -> Dict[str, int]:
    result = i18n_service.seed_all(db)
    logger.info("i18n seed run by user %s: %s", current_user["user_id"], result)
    return result


@router.put(
    "/translations",
    status_code=status.HTTP_200_OK,
    summary="Create or update a translation string (admin)",
)
async def upsert_translation(
    payload: UpsertTranslationRequest,
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
) -> Dict[str, str]:
    row = i18n_service.upsert_translation(
        db,
        locale=payload.locale,
        key=payload.key,
        value=payload.value,
        namespace=payload.namespace,
    )
    return {"locale": payload.locale, "namespace": row.namespace, "key": row.key, "value": row.value}


@router.post(
    "/translations/bulk",
    summary="Bulk create/update translation strings (admin)",
)
async def bulk_upsert(
    payload: BulkUpsertRequest,
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
) -> Dict[str, object]:
    count = i18n_service.bulk_upsert(
        db,
        locale=payload.locale,
        entries=payload.entries,
        namespace=payload.namespace,
    )
    return {"locale": payload.locale, "updated": count}
