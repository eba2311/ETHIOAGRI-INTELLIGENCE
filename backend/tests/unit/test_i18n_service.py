"""
i18n Service Tests — Phase 15

Covers Accept-Language negotiation, seeding, translation retrieval with
fallback, string management and per-user language preferences.
"""

import pytest

from app.services import i18n_service
from app.services.i18n_service import (
    DEFAULT_LOCALE,
    bulk_upsert,
    get_flat_translations,
    get_translations,
    parse_accept_language,
    resolve_locale,
    seed_all,
    set_user_preference,
    upsert_translation,
)
from app.exceptions import ResourceNotFoundError, ValidationError


class TestLocaleNegotiation:
    def test_parse_orders_by_quality(self):
        parsed = parse_accept_language("am-ET,am;q=0.9,en;q=0.8")
        codes = [code for code, _ in parsed]
        assert codes[0] == "am"
        assert "en" in codes

    def test_parse_empty(self):
        assert parse_accept_language(None) == []
        assert parse_accept_language("") == []

    def test_resolve_supported(self):
        assert resolve_locale("am-ET,am;q=0.9") == "am"

    def test_resolve_region_variant(self):
        assert resolve_locale("ar-SA") == "ar"

    def test_resolve_unknown_falls_back(self):
        assert resolve_locale("fr-FR,de;q=0.8") == DEFAULT_LOCALE

    def test_resolve_none(self):
        assert resolve_locale(None) == DEFAULT_LOCALE


class TestSeeding:
    def test_seed_creates_all_languages(self, db):
        result = seed_all(db)
        assert result["languages"] == 5
        assert result["translations"] > 0

    def test_seed_is_idempotent(self, db):
        seed_all(db)
        second = seed_all(db)
        assert second == {"languages": 0, "translations": 0}


class TestTranslations:
    def setup_seeded(self, db):
        seed_all(db)
        return db

    def test_flat_translations_contains_keys(self, db):
        self.setup_seeded(db)
        flat = get_flat_translations(db, "am")
        assert flat["nav.reports"] == "ሪፖርቶች"
        assert "nav.reports" in flat

    def test_grouped_by_namespace(self, db):
        self.setup_seeded(db)
        grouped = get_translations(db, "en")
        assert "nav" in grouped
        assert grouped["nav"]["nav.executive"] == "Executive"

    def test_fallback_to_default_for_missing_locale_strings(self, db):
        self.setup_seeded(db)
        # Remove one Amharic string, expect English fallback
        from app.models.i18n import Language, Translation
        am = db.query(Language).filter(Language.code == "am").first()
        db.query(Translation).filter(
            Translation.language_id == am.id,
            Translation.key == "nav.reports",
        ).delete()
        db.commit()

        flat = get_flat_translations(db, "am")
        assert flat["nav.reports"] == "Reports"

    def test_unknown_locale_raises(self, db):
        self.setup_seeded(db)
        with pytest.raises(ResourceNotFoundError):
            get_flat_translations(db, "xx")

    def test_upsert_creates_and_updates(self, db):
        self.setup_seeded(db)
        row = upsert_translation(db, "en", "custom.hello", "Hello")
        assert row.value == "Hello"
        row2 = upsert_translation(db, "en", "custom.hello", "Hi there")
        assert row2.value == "Hi there"

    def test_upsert_rejects_unnamespaced_key(self, db):
        self.setup_seeded(db)
        with pytest.raises(ValidationError):
            upsert_translation(db, "en", "hello", "Hello")

    def test_bulk_upsert(self, db):
        self.setup_seeded(db)
        count = bulk_upsert(db, "om", {"nav.extra": "Dabalata", "nav.help": "Gargaarsa"})
        assert count == 2
        flat = get_flat_translations(db, "om")
        assert flat["nav.extra"] == "Dabalata"


class TestUserPreference:
    def test_set_preference_valid(self, db, create_test_user):
        seed_all(db)
        user = create_test_user()
        pref = set_user_preference(db, user.id, "am")
        assert pref.language_code == "am"
        assert i18n_service.get_user_preference(db, user.id) == "am"

    def test_set_preference_invalid(self, db, create_test_user):
        seed_all(db)
        user = create_test_user()
        with pytest.raises(ValidationError):
            set_user_preference(db, user.id, "zz")

    def test_default_preference(self, db, create_test_user):
        seed_all(db)
        user = create_test_user()
        assert i18n_service.get_user_preference(db, user.id) == DEFAULT_LOCALE
