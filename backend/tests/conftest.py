"""
Test Configuration and Fixtures

Shared test setup, database configuration, and fixtures for unit and integration tests.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.database.base import Base
from app.database import get_db
from app.config import settings
from app.utils.security import hash_password


# ==================== DATABASE SETUP ====================

# Use in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def engine():
    """Create test database engine."""
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db(engine):
    """Create test database session."""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db_session = TestingSessionLocal()

    # Clear data before each test
    for table in reversed(Base.metadata.sorted_tables):
        db_session.execute(table.delete())
    db_session.commit()

    yield db_session

    db_session.close()


# ==================== TEST CLIENT ====================

@pytest.fixture
def client(db):
    """Create test client."""
    # Override database dependency
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)
    yield client

    # Clean up
    app.dependency_overrides.clear()


# ==================== TEST DATA ====================

@pytest.fixture
def test_user_data():
    """Create test user data."""
    return {
        "email": "testuser@ethioagri.org",
        "password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "User",
        "phone_number": "+251912345678",
    }


@pytest.fixture
def test_admin_data():
    """Create test admin user data."""
    return {
        "email": "admin@ethioagri.org",
        "password": "AdminPassword123!",
        "first_name": "Admin",
        "last_name": "User",
        "phone_number": "+251987654321",
        "roles": ["SUPER_ADMIN"],
    }


# ==================== HELPER FUNCTIONS ====================

@pytest.fixture
def create_test_user(db):
    """Create a test user in database."""
    from app.models.user import User
    from app.models.role import Role

    def _create_user(
        email: str = "testuser@ethioagri.org",
        password: str = "TestPassword123!",
        first_name: str = "Test",
        last_name: str = "User",
        phone_number: str = None,
        is_active: bool = True,
        is_verified: bool = True,
        roles: list = None,
    ):
        user = User(
            email=email,
            hashed_password=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            is_active=is_active,
            is_verified=is_verified,
        )

        db.add(user)
        db.flush()

        # Assign roles if provided
        if roles:
            for role_name in roles:
                role = db.query(Role).filter(Role.name == role_name).first()
                if role:
                    user.roles.append(role)

        db.commit()
        return user

    return _create_user


@pytest.fixture
def create_test_admin(db):
    """Create a test admin user in database."""
    from app.models.user import User
    from app.models.role import Role, Permission

    def _create_admin(
        email: str = "admin@ethioagri.org",
        password: str = "AdminPassword123!",
        first_name: str = "Admin",
        last_name: str = "User",
    ):
        # Create permissions
        permissions = [
            Permission(name="USER_READ", code="user_read", category="user", action="read"),
            Permission(name="USER_CREATE", code="user_create", category="user", action="create"),
            Permission(name="USER_UPDATE", code="user_update", category="user", action="update"),
            Permission(name="USER_DELETE", code="user_delete", category="user", action="delete"),
        ]
        for perm in permissions:
            db.add(perm)

        db.flush()

        # Create admin role
        admin_role = Role(
            name="SUPER_ADMIN",
            description="Super administrator with all permissions",
            is_system_role=True,
            is_active=True,
        )

        for perm in permissions:
            admin_role.permissions.append(perm)

        db.add(admin_role)
        db.flush()

        # Create admin user
        admin_user = User(
            email=email,
            hashed_password=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            is_active=True,
            is_verified=True,
        )

        admin_user.roles.append(admin_role)
        db.add(admin_user)
        db.commit()

        return admin_user

    return _create_admin


@pytest.fixture
def create_test_role(db):
    """Create a test role in database."""
    from app.models.role import Role

    def _create_role(
        name: str = "user",
        description: str = "User role",
        is_system_role: bool = False,
        is_active: bool = True,
    ):
        role = Role(
            name=name,
            description=description,
            is_system_role=is_system_role,
            is_active=is_active,
        )

        db.add(role)
        db.commit()
        return role

    return _create_role


@pytest.fixture
def create_test_region(db):
    """Create a test region."""
    from app.models.geographic import Region

    def _create_region(
        name: str = "Oromia",
        code: str = "OR",
        name_am: str = "ኦሮሚያ",
        latitude: float = 9.5,
        longitude: float = 40.5,
        is_active: bool = True,
    ):
        region = Region(
            name=name,
            code=code,
            name_am=name_am,
            latitude=latitude,
            longitude=longitude,
            is_active=is_active,
        )
        db.add(region)
        db.commit()
        return region

    return _create_region


@pytest.fixture
def create_test_zone(db):
    """Create a test zone."""
    from app.models.geographic import Zone, Region

    def _create_zone(
        region_id: int = None,
        name: str = "West Hararghe",
        code: str = "WH",
        name_am: str = "ምዕራብ ሐረርጌ",
    ):
        # Create region if not provided
        if region_id is None:
            region = Region(
                name="Oromia",
                code="OR",
                name_am="ኦሮሚያ",
                is_active=True,
            )
            db.add(region)
            db.commit()
            region_id = region.id

        zone = Zone(
            region_id=region_id,
            name=name,
            code=code,
            name_am=name_am,
            is_active=True,
        )
        db.add(zone)
        db.commit()
        return zone

    return _create_zone


@pytest.fixture
def create_test_district(db):
    """Create a test district."""
    from app.models.geographic import District

    def _create_district(
        zone_id: int = None,
        name: str = "Chiro",
        code: str = "CHIRO",
        name_am: str = "ቺሮ",
        is_active: bool = True,
        population_estimate: int = None,
        climate_zone: str = None,
    ):
        if zone_id is None:
            from app.models.geographic import Region, Zone
            region = db.query(Region).filter(Region.code == "ORT").first()
            if region is None:
                region = Region(name="Oromia District Test", code="ORT", is_active=True)
                db.add(region)
                db.commit()
            zone = db.query(Zone).filter(
                Zone.region_id == region.id,
                Zone.code == "WH",
            ).first()
            if zone is None:
                zone = Zone(
                    region_id=region.id,
                    name="West Hararghe",
                    code="WH",
                    is_active=True,
                )
                db.add(zone)
                db.commit()
            zone_id = zone.id

        district = District(
            zone_id=zone_id,
            name=name,
            code=code,
            name_am=name_am,
            is_active=is_active,
            population_estimate=population_estimate,
            climate_zone=climate_zone,
        )
        db.add(district)
        db.commit()
        return district

    return _create_district


@pytest.fixture
def create_test_season(db):
    """Create a test season."""
    from app.models.season import Season
    from datetime import date, timedelta

    def _create_season(
        name: str = "Belg 2024",
        code: str = "BELG2024",
        year: int = 2024,
        season_number: int = 1,
        start_date: date = None,
        end_date: date = None,
        status: str = "PLANNING",
        is_primary: bool = False,
    ):
        if start_date is None:
            today = date.today()
            start_date = today
            end_date = today + timedelta(days=120)

        season = Season(
            name=name,
            code=code,
            year=year,
            season_number=season_number,
            start_date=start_date,
            end_date=end_date,
            planting_period_start=start_date + timedelta(days=10),
            planting_period_end=start_date + timedelta(days=70),
            purchasing_period_start=start_date - timedelta(days=30),
            purchasing_period_end=start_date + timedelta(days=90),
            forecast_deadline_date=start_date - timedelta(days=20),
            status=status,
            is_primary=is_primary,
            is_active=True,
            created_by=1,
        )
        db.add(season)
        db.commit()
        return season

    return _create_season


@pytest.fixture
def create_test_category(db):
    """Create a test product category."""
    from app.models.product import ProductCategory

    def _create_category(
        name: str = "Cereals",
        code: str = "CERE",
        description: str = "Cereal crops",
        is_active: bool = True,
    ):
        category = ProductCategory(
            name=name,
            code=code,
            description=description,
            is_active=is_active,
            created_by=1,
            updated_by=1,
        )
        db.add(category)
        db.commit()
        return category

    return _create_category


@pytest.fixture
def create_test_unit(db):
    """Create a test unit of measure."""
    from app.models.product import UnitOfMeasure

    def _create_unit(
        name: str = "Kilogram",
        abbreviation: str = "KG",
        to_base_unit_factor: float = 1.0,
        base_unit: str = "KILOGRAM",
        is_active: bool = True,
    ):
        unit = UnitOfMeasure(
            name=name,
            abbreviation=abbreviation,
            to_base_unit_factor=to_base_unit_factor,
            base_unit=base_unit,
            is_active=is_active,
            created_by=1,
            updated_by=1,
        )
        db.add(unit)
        db.commit()
        return unit

    return _create_unit


@pytest.fixture
def create_test_product(db):
    """Create a test product."""
    from app.models.product import Product, ProductCategory, UnitOfMeasure

    def _create_product(
        name: str = "Wheat",
        code: str = "WHT001",
        category_id: int = None,
        unit_of_measure_id: int = None,
        description: str = "High quality wheat",
        is_active: bool = True,
    ):
        # Create category if not provided
        if category_id is None:
            category = ProductCategory(
                name="Cereals",
                code="CERE",
                is_active=True,
                created_by=1,
                updated_by=1,
            )
            db.add(category)
            db.commit()
            category_id = category.id

        # Create unit if not provided
        if unit_of_measure_id is None:
            unit = UnitOfMeasure(
                name="Kilogram",
                abbreviation="KG",
                to_base_unit_factor=1.0,
                is_active=True,
                created_by=1,
                updated_by=1,
            )
            db.add(unit)
            db.commit()
            unit_of_measure_id = unit.id

        product = Product(
            name=name,
            code=code,
            description=description,
            category_id=category_id,
            unit_of_measure_id=unit_of_measure_id,
            is_active=is_active,
            created_by=1,
            updated_by=1,
        )
        db.add(product)
        db.commit()
        return product

    return _create_product


@pytest.fixture
def get_auth_headers(client):
    """Get authorization headers after login."""
    def _get_headers(email: str, password: str):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert response.status_code == 200
        tokens = response.json()["tokens"]
        return {"Authorization": f"Bearer {tokens['access_token']}"}

    return _get_headers


# ==================== COMPOSITE FIXTURES ====================

@pytest.fixture
def test_user_id(db, create_test_user):
    """Create a test user and return its ID."""
    user = create_test_user()
    return user.id


@pytest.fixture
def test_category_id(db, create_test_category):
    """Create a test category and return its ID."""
    category = create_test_category()
    return category.id


@pytest.fixture
def test_unit_id(db, create_test_unit):
    """Create a test unit and return its ID."""
    unit = create_test_unit()
    return unit.id


@pytest.fixture
def test_product_id(db, create_test_product):
    """Create a test product and return its ID."""
    product = create_test_product()
    return product.id


@pytest.fixture
def test_zone_id(db, create_test_zone):
    """Create a test zone and return its ID."""
    zone = create_test_zone()
    return zone.id


@pytest.fixture
def test_district_id(db, create_test_district):
    """Create a test district and return its ID."""
    district = create_test_district()
    return district.id


@pytest.fixture
def test_season_id(db, create_test_season):
    """Create a test season and return its ID."""
    season = create_test_season()
    return season.id
