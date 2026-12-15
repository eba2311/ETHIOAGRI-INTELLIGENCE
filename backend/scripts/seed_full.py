"""
Idempotent operational seed data for local and development environments.

Creates enough real-looking reference and business data for the dashboards,
forecasting, inventory, purchasing, and reporting modules to be useful.
"""

import os
import sys
import json
import hashlib
from datetime import date, timedelta, datetime

BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app.database.database import SessionLocal
from app.utils.security import hash_password
from app.models.user import User
from app.models.role import Role
from app.models.geographic import Region, Zone, District
from app.models.season import Season
from app.models.product import ProductCategory, UnitOfMeasure, Product
from app.models.forecast import HistoricalDemand, ForecastMethod, Forecast, ForecastAccuracy
from app.models.inventory import (
    Warehouse,
    InventoryStock,
    InventoryTransaction,
    StockLevelHistory,
    InventoryExpiration,
)
from app.models.purchasing import (
    Supplier,
    SupplierProduct,
    PurchaseOrder,
    PurchaseOrderItem,
    SupplierPayment,
    SupplierPerformance,
)
from app.models.reporting import ReportTemplate


REGIONS = [
    ("Oromia", "OR", "ኦሮሚያ"),
    ("Amhara", "AM", "አማራ"),
    ("Tigray", "TI", "ትግራይ"),
    ("Sidama", "SI", "ሲዳማ"),
    ("Central Ethiopia", "CE", "የመካከለኛ ኢትዮጵያ"),
    ("South Ethiopia", "SE", "የደቡብ ኢትዮጵያ"),
    ("South West Ethiopia", "SW", "የደቡብ ምዕራብ ኢትዮጵያ"),
    ("Afar", "AF", "አፋር"),
    ("Somali", "SO", "ሶማሌ"),
    ("Benishangul-Gumuz", "BG", "ቤንሻንጉል ጉሙዝ"),
    ("Gambela", "GA", "ጋምቤላ"),
    ("Harari", "HA", "ሐረሪ"),
    ("Addis Ababa", "AA", "አዲስ አበባ"),
    ("Dire Dawa", "DD", "ድረ ዳዋ"),
]

DISTRICT_ZONE_DATA = [
    ("OR", "East Hararghe", "EH", ["Babile", "Fedis", "Goro Gutu", "Haramaya", "Jarso", "Kersa", "Kurfa Chele", "Meta"]),
    ("OR", "West Hararghe", "WH", ["Chiro", "Darolebu", "Gumbi Bordede", "Hawi Gudina", "Mesela", "Tulo"]),
    ("OR", "West Shewa", "WS", ["Ambo", "Bako Tibbe", "Ginde Beret", "Jeldu", "Holeta"]),
    ("AM", "North Gondar", "NG", ["Gondar Zuria", "Dembiya", "Wogera"]),
    ("AM", "South Wollo", "SWO", ["Dessie Zuria", "Kalu", "Kutaber"]),
    ("TI", "Central Tigray", "CT", ["Mekelle", "Axum", "Adwa"]),
    ("SI", "Sidama Zone", "SZ", ["Hawassa Zuria", "Yirgalem", "Aleta Wendo"]),
    ("CE", "Gurage", "GU", ["Welkite", "Butajira", "Edo"]),
    ("SE", "Gedeo", "GE", ["Dilla Zuria", "Yirgacheffe", "Wonago"]),
    ("AF", "Zone 3", "A3", ["Awash", "Amibara", "Gewane"]),
    ("SO", "Liben", "LI", ["Dollo Ado", "Filtu", "Hudet"]),
    ("AA", "Addis Ababa", "AAZ", ["Bole", "Arada", "Lemi Kura"]),
]


def _geometry_points(geometry):
    if not geometry:
        return []
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates") or []
    points = []

    def collect(value):
        if not value:
            return
        if isinstance(value[0], (int, float)):
            points.append((float(value[0]), float(value[1])))
        else:
            for item in value:
                collect(item)

    collect(coordinates)
    return points


def _geometry_centroid(geometry):
    points = _geometry_points(geometry)
    if not points:
        return None
    longitude = sum(point[0] for point in points) / len(points)
    latitude = sum(point[1] for point in points) / len(points)
    return latitude, longitude


def _point_in_ring(longitude, latitude, ring):
    inside = False
    if not ring:
        return False
    j = len(ring) - 1
    for i, point in enumerate(ring):
        xi, yi = float(point[0]), float(point[1])
        xj, yj = float(ring[j][0]), float(ring[j][1])
        intersects = ((yi > latitude) != (yj > latitude)) and (
            longitude < (xj - xi) * (latitude - yi) / ((yj - yi) or 1e-12) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def _geometry_contains(geometry, latitude, longitude):
    if not geometry:
        return False
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates") or []
    if geometry_type == "Polygon":
        return _point_in_ring(longitude, latitude, coordinates[0])
    if geometry_type == "MultiPolygon":
        return any(
            _point_in_ring(longitude, latitude, polygon[0])
            for polygon in coordinates
        )
    return False


def _stable_code(prefix, value, length=10):
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest().upper()
    return f"{prefix}{digest[: max(1, length - len(prefix))]}"


ADM2_REGION_CODES = {
    "Afder": "SO", "Agnuak": "GA", "Arsi": "OR", "Asosa": "BG",
    "Awi/Agew": "AM", "Bale": "OR", "Bench Maji": "SW", "Borena": "OR",
    "Central": "TI", "Dawro": "SE", "Dire Dawa": "DD", "Doolo": "SO",
    "East Gojam": "AM", "East Harerge": "OR", "East Wellega": "OR",
    "Eastern": "TI", "Fafan": "SO", "Gedio": "SE", "Guji": "OR",
    "Hareri": "HA", "Horo Guduru": "OR", "Ilubabor": "OR", "Jarar": "SO",
    "Jimma": "OR", "Keffa": "SW", "Kelem Wellega": "OR", "Kemashi": "BG",
    "Korahe": "SO", "Liben": "SO", "Majang": "GA", "Metekel": "BG",
    "Nogob": "SO", "North Gonder": "AM", "North Shewa(R3)": "AM",
    "North Shewa(R4)": "OR", "North Western": "TI", "North Wollo": "AM",
    "Nuer": "GA", "Oromia": "OR", "Region 14": "AA",
    "Segen Peoples'": "SE", "Shabelle": "SO", "Sheka": "SW",
    "Sidama": "SI", "Siti": "AF", "South Gonder": "AM",
    "South Omo": "SE", "South West Shewa": "OR", "South Wollo": "AM",
    "Southern": "SE", "Wag Himra": "AM", "West Arsi": "OR",
    "West Gojam": "AM", "West Harerge": "OR", "West Shewa": "OR",
    "West Wellega": "OR", "Western": "TI", "Wolayita": "SE",
    "Zone 1": "AF", "Zone 2": "AF", "Zone 3": "AF", "Zone 4": "AF",
    "Zone 5": "AF",
}


def seed():
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == "admin@ethioagri.com").first()
        if not admin:
            admin = User(
                email="admin@ethioagri.com",
                username="admin",
                first_name="System",
                last_name="Admin",
                hashed_password=hash_password("AdminPass123!"),
                is_active=True,
                is_verified=True,
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)

        admin_role = db.query(Role).filter(Role.name.in_(["SUPER_ADMIN", "super_admin", "system_admin"])).first()
        if not admin_role:
            admin_role = Role(
                name="SUPER_ADMIN",
                description="Full platform administrator",
                is_system_role=True,
                is_active=True,
            )
            db.add(admin_role)
            db.commit()
            db.refresh(admin_role)
        if admin_role not in admin.roles:
            admin.roles.append(admin_role)
            db.commit()

        region_map = {}
        for name, code, name_am in REGIONS:
            region = db.query(Region).filter(Region.code == code).first()
            if not region:
                region = Region(name=name, code=code, name_am=name_am, is_active=True)
                db.add(region)
                db.commit()
                db.refresh(region)
            region_map[code] = region

        district_map = {}
        for region_code, zone_name, zone_code, district_names in DISTRICT_ZONE_DATA:
            region = region_map[region_code]
            zone = db.query(Zone).filter(
                Zone.region_id == region.id,
                Zone.code == zone_code,
            ).first()
            if not zone:
                zone = Zone(
                    region_id=region.id,
                    name=zone_name,
                    code=zone_code,
                    is_active=True,
                )
                db.add(zone)
                db.commit()
                db.refresh(zone)
            for district_name in district_names:
                district_code = "".join(
                    character for character in district_name.upper()
                    if character.isalpha()
                )[:10]
                district = db.query(District).filter(
                    District.zone_id == zone.id,
                    District.code == district_code,
                ).first()
                if not district:
                    district = District(
                        zone_id=zone.id,
                        name=district_name,
                        code=district_code,
                        is_active=True,
                        population_estimate=85000,
                        climate_zone="MIDLAND",
                        created_by=admin.id,
                        updated_by=admin.id,
                    )
                    db.add(district)
                    db.commit()
                    db.refresh(district)
                district_map[district_name] = district

        # Import the 2016 GeoBoundaries ADM2 (zone) and ADM3 (woreda/district)
        # reference dataset when it is available beside the repository.
        project_root = os.path.dirname(BACKEND_ROOT)
        adm1_path = os.path.join(project_root, "adm1.geojson")
        adm2_path = os.path.join(project_root, "adm2.geojson")
        adm3_path = os.path.join(project_root, "adm3.geojson")

        if all(os.path.exists(path) for path in (adm1_path, adm2_path, adm3_path)):
            with open(adm1_path, "r", encoding="utf-8") as file:
                adm1_data = json.load(file)
            with open(adm2_path, "r", encoding="utf-8") as file:
                adm2_data = json.load(file)
            with open(adm3_path, "r", encoding="utf-8") as file:
                adm3_data = json.load(file)

            adm1_region_codes = {
                "Addis Ababa": "AA",
                "Amhara": "AM",
                "Beneshangul Gumu": "BG",
                "Oromia": "OR",
                "Somali": "SO",
                "Tigray": "TI",
            }

            adm2_zones = {}
            for adm2_feature in adm2_data.get("features", []):
                properties = adm2_feature.get("properties") or {}
                zone_name = (properties.get("shapeName") or "").replace("\n", " ").strip()
                if not zone_name:
                    continue

                region_code = ADM2_REGION_CODES.get(zone_name)
                if not region_code:
                    zone_centroid = _geometry_centroid(adm2_feature.get("geometry"))
                    if zone_centroid:
                        latitude, longitude = zone_centroid
                        for adm1_feature in adm1_data.get("features", []):
                            if _geometry_contains(
                                adm1_feature.get("geometry"),
                                latitude,
                                longitude,
                            ):
                                adm1_name = (adm1_feature["properties"].get("shapeName") or "").strip()
                                region_code = adm1_region_codes.get(adm1_name)
                                break
                if not region_code:
                    continue

                region = region_map.get(region_code)
                if not region:
                    continue
                zone_code = _stable_code("Z", f"{region_code}:{zone_name}")
                zone = db.query(Zone).filter(
                    Zone.region_id == region.id,
                    Zone.code == zone_code,
                ).first()
                if not zone:
                    zone = Zone(
                        region_id=region.id,
                        name=zone_name,
                        code=zone_code,
                        is_active=True,
                    )
                    db.add(zone)
                    db.flush()
                zone_centroid = _geometry_centroid(adm2_feature.get("geometry"))
                if zone_centroid:
                    zone.latitude, zone.longitude = zone_centroid[0], zone_centroid[1]
                adm2_zones[id(adm2_feature)] = zone

            for adm3_feature in adm3_data.get("features", []):
                properties = adm3_feature.get("properties") or {}
                district_name = (properties.get("shapeName") or "").strip()
                if not district_name:
                    continue

                district_centroid = _geometry_centroid(adm3_feature.get("geometry"))
                parent_zone = None
                if district_centroid:
                    latitude, longitude = district_centroid
                    for adm2_feature in adm2_data.get("features", []):
                        if not _geometry_contains(
                            adm2_feature.get("geometry"),
                            latitude,
                            longitude,
                        ):
                            continue
                        adm2_name = (
                            adm2_feature.get("properties", {}).get("shapeName") or ""
                        ).replace("\n", " ").strip()
                        region_code = ADM2_REGION_CODES.get(adm2_name)
                        if region_code:
                            region = region_map.get(region_code)
                            if region:
                                zone_code = _stable_code("Z", f"{region_code}:{adm2_name}")
                                parent_zone = db.query(Zone).filter(
                                    Zone.region_id == region.id,
                                    Zone.code == zone_code,
                                ).first()
                        if parent_zone:
                            break

                if not parent_zone:
                    continue

                shape_id = properties.get("shapeID") or district_name
                district_code = _stable_code("D", f"{parent_zone.code}:{shape_id}")
                district = db.query(District).filter(
                    District.zone_id == parent_zone.id,
                    District.code == district_code,
                ).first()
                if not district:
                    district = District(
                        zone_id=parent_zone.id,
                        name=district_name,
                        code=district_code,
                        is_active=True,
                        created_by=admin.id,
                        updated_by=admin.id,
                    )
                    db.add(district)
                    db.flush()

                if district_centroid:
                    district.latitude, district.longitude = (
                        district_centroid[0],
                        district_centroid[1],
                    )
                district.set_boundary_geojson(adm3_feature)
                district_map[district_name] = district

            db.commit()

        # The national woreda count changes over time. Seed only the verified
        # geographic dataset and remove clearly synthetic placeholder records.
        db.query(District).filter(District.name.like("District %")).delete(
            synchronize_session=False
        )
        db.query(Zone).filter(
            Zone.name.like("% National Zone"),
            Zone.code.like("REG%"),
        ).delete(synchronize_session=False)
        db.commit()

        categories = {}
        for name, code in [
            ("Fertilizer", "FERT"),
            ("Seed", "SEED"),
            ("Crop Protection", "PROTECT"),
            ("Farm Tools", "TOOLS"),
        ]:
            category = db.query(ProductCategory).filter(ProductCategory.code == code).first()
            if not category:
                category = ProductCategory(
                    name=name,
                    code=code,
                    is_active=True,
                    created_by=admin.id,
                    updated_by=admin.id,
                )
                db.add(category)
                db.commit()
                db.refresh(category)
            categories[code] = category

        unit = db.query(UnitOfMeasure).filter(UnitOfMeasure.abbreviation == "KG").first()
        if not unit:
            unit = UnitOfMeasure(
                name="Kilogram",
                abbreviation="KG",
                to_base_unit_factor=1.0,
                base_unit="KILOGRAM",
                is_active=True,
                created_by=admin.id,
                updated_by=admin.id,
            )
            db.add(unit)
            db.commit()
            db.refresh(unit)

        products = {}
        product_specs = [
            ("DAP Fertilizer", "DAP", "FERT"),
            ("Urea Fertilizer", "UREA", "FERT"),
            ("NPS Fertilizer", "NPS", "FERT"),
            ("Hybrid Maize Seed", "MAIZE", "SEED"),
            ("Improved Wheat Seed", "WHEAT", "SEED"),
            ("Teff Seed", "TEFF", "SEED"),
            ("Selective Herbicide", "HERB", "PROTECT"),
        ]
        for name, code, category_code in product_specs:
            product = db.query(Product).filter(Product.code == code).first()
            if not product:
                product = Product(
                    name=name,
                    code=code,
                    category_id=categories[category_code].id,
                    unit_of_measure_id=unit.id,
                    is_active=True,
                    created_by=admin.id,
                    updated_by=admin.id,
                )
                db.add(product)
                db.commit()
                db.refresh(product)
            products[code] = product

        today = date.today()
        season = db.query(Season).filter(Season.code == "MEHER2026").first()
        if not season:
            season = Season(
                name="Meher 2026",
                code="MEHER2026",
                year=2026,
                season_number=2,
                start_date=today,
                end_date=today + timedelta(days=180),
                planting_period_start=today + timedelta(days=15),
                planting_period_end=today + timedelta(days=75),
                purchasing_period_start=today - timedelta(days=30),
                purchasing_period_end=today + timedelta(days=120),
                forecast_deadline_date=today + timedelta(days=30),
                status="ACTIVE",
                is_primary=True,
                is_active=True,
                created_by=admin.id,
                updated_by=admin.id,
            )
            db.add(season)
            db.commit()
            db.refresh(season)

        method = db.query(ForecastMethod).filter(ForecastMethod.code == "BASELINE").first()
        if not method:
            method = ForecastMethod(
                name="Baseline Moving Average",
                code="BASELINE",
                description="Simple baseline demand forecast",
                parameters={"window": 3},
                is_active=True,
            )
            db.add(method)
            db.commit()
            db.refresh(method)

        forecast_methods = [
            ("Simple Average", "SIMPLE_AVG", "Simple average demand forecast"),
            ("Exponential Smoothing", "EXP_SMOOTH", "Exponential smoothing forecast"),
            ("Weighted Average", "WEIGHTED_AVG", "Recency-weighted average forecast"),
            ("Linear Regression", "LINEAR_REG", "Trend-based linear regression forecast"),
            ("ARIMA Time Series", "ARIMA", "ARIMA-compatible trend forecast"),
            ("Automatic Model Selection", "AUTO", "Automatically select the best available model"),
        ]
        for name, code, description in forecast_methods:
            if db.query(ForecastMethod).filter(ForecastMethod.code == code).first():
                continue
            db.add(ForecastMethod(
                name=name,
                code=code,
                description=description,
                parameters={},
                is_active=True,
                created_by=admin.id,
                updated_by=admin.id,
            ))
        db.commit()

        suppliers = {}
        for name, code in [
            ("Ethio Agro Supply", "EAS"),
            ("GreenSeed Ethiopia", "GSE"),
            ("FertPlus Ethiopia", "FPE"),
            ("Harvest Inputs", "HARV"),
        ]:
            supplier = db.query(Supplier).filter(Supplier.code == code).first()
            if not supplier:
                supplier = Supplier(
                    name=name,
                    code=code,
                    phone_number="+251911000000",
                    city="Addis Ababa",
                    rating=4,
                    is_active=True,
                )
                db.add(supplier)
                db.commit()
                db.refresh(supplier)
            suppliers[code] = supplier

        warehouses = {}
        for region_code, name, code in [
            ("AA", "Central Distribution Warehouse", "CDW"),
            ("OR", "Oromia Regional Warehouse", "ORW"),
            ("AM", "Amhara Regional Warehouse", "AMW"),
            ("TI", "Tigray Regional Warehouse", "TIW"),
        ]:
            warehouse = db.query(Warehouse).filter(Warehouse.code == code).first()
            if not warehouse:
                warehouse = Warehouse(
                    name=name,
                    code=code,
                    location=region_map[region_code].name,
                    district_id=None,
                    capacity_tons=5000,
                    current_usage_tons=0,
                    is_active=True,
                    created_by=admin.id,
                    updated_by=admin.id,
                )
                db.add(warehouse)
                db.commit()
                db.refresh(warehouse)
            warehouses[code] = warehouse

        unit_prices = {
            "DAP": 2600.0,
            "UREA": 2200.0,
            "NPS": 2400.0,
            "MAIZE": 4800.0,
            "WHEAT": 5200.0,
            "TEFF": 6800.0,
            "HERB": 3900.0,
        }
        for supplier_index, (supplier_code, supplier) in enumerate(suppliers.items()):
            for product_code, product in products.items():
                supplier_product = db.query(SupplierProduct).filter(
                    SupplierProduct.supplier_id == supplier.id,
                    SupplierProduct.product_id == product.id,
                ).first()
                if not supplier_product:
                    supplier_product = SupplierProduct(
                        supplier_id=supplier.id,
                        product_id=product.id,
                        supplier_product_code=f"{supplier_code}-{product_code}",
                        unit_price=unit_prices[product_code] * (1 + supplier_index * 0.02),
                        minimum_order_quantity=100,
                        lead_time_days=7 + supplier_index,
                        is_available=True,
                    )
                    db.add(supplier_product)
        db.commit()

        report_templates = [
            ("Sales Summary", "SALES_SUMMARY", "OPERATIONAL", "SALES", ["date", "total_sales", "num_orders"]),
            ("Inventory Valuation", "INVENTORY_VALUATION", "OPERATIONAL", "INVENTORY", ["product", "quantity", "value"]),
            ("Supplier Performance", "SUPPLIER_PERFORMANCE", "OPERATIONAL", "SUPPLIER", ["supplier", "orders", "on_time_percent"]),
            ("Financial Health", "FINANCIAL_HEALTH", "FINANCIAL", "FINANCIAL", ["period", "revenue", "expenses", "profit"]),
            ("Forecast Summary", "FORECAST_SUMMARY", "AGRICULTURAL", "FORECASTING", ["product", "predicted_quantity", "accuracy"]),
        ]
        for name, code, report_type, category, columns in report_templates:
            template = db.query(ReportTemplate).filter(ReportTemplate.code == code).first()
            if not template:
                template = ReportTemplate(
                    name=name,
                    code=code,
                    description=f"{name} report template",
                    report_type=report_type,
                    category=category,
                    template_config={
                        "data_sources": [category.lower()],
                        "aggregation": "SUMMARY",
                    },
                    default_filters={"start_date": str(today - timedelta(days=365)), "end_date": str(today)},
                    columns_to_display=columns,
                    sort_by=[{"field": columns[0], "order": "DESC"}],
                    created_by=admin.id,
                    is_active=True,
                )
                db.add(template)
        db.commit()

        for index, (product_code, product) in enumerate(products.items(), start=1):
            for warehouse_code, warehouse in warehouses.items():
                stock = db.query(InventoryStock).filter(
                    InventoryStock.product_id == product.id,
                    InventoryStock.warehouse_id == warehouse.id,
                ).first()
                quantity = {
                    "DAP": 260,
                    "UREA": 920,
                    "NPS": 680,
                    "MAIZE": 1450,
                    "WHEAT": 340,
                    "TEFF": 180,
                    "HERB": 760,
                }.get(product_code, 350) + (index * 20)
                if not stock:
                    stock = InventoryStock(
                        product_id=product.id,
                        warehouse_id=warehouse.id,
                        quantity_in_stock=quantity,
                        unit_of_measure="KG",
                        reorder_point=300,
                        reorder_quantity=500,
                        is_active=True,
                        created_by=admin.id,
                        updated_by=admin.id,
                    )
                    db.add(stock)
                    db.commit()

        district_values = db.query(District).filter(District.deleted_at.is_(None)).all()
        supplier_values = list(suppliers.values())
        product_values = list(products.values())
        for order_index in range(60):
            district = district_values[order_index % len(district_values)]
            supplier = supplier_values[order_index % len(supplier_values)]
            product = product_values[order_index % len(product_values)]
            order_number = f"SEED-PO-{2026}-{order_index + 1:04d}"
            order = db.query(PurchaseOrder).filter(
                PurchaseOrder.order_number == order_number
            ).first()
            if not order:
                order_date = today - timedelta(days=5 + order_index * 2)
                expected_delivery = order_date + timedelta(days=10)
                status = (
                    "COMPLETED" if order_index < 40
                    else "CONFIRMED" if order_index < 50
                    else "SUBMITTED"
                )
                delivery = expected_delivery - timedelta(days=1) if status == "COMPLETED" else None
                quantity = 200 + order_index * 25
                unit_price = unit_prices[product.code]
                total_amount = quantity * unit_price
                order = PurchaseOrder(
                    order_number=order_number,
                    supplier_id=supplier.id,
                    district_id=district.id,
                    season_id=season.id,
                    order_date=order_date,
                    expected_delivery_date=expected_delivery,
                    delivery_date=delivery,
                    total_amount=float(total_amount),
                    status=status,
                    payment_status="PAID" if status == "COMPLETED" else "UNPAID",
                    created_by=admin.id,
                    updated_by=admin.id,
                )
                db.add(order)
                db.commit()
                db.refresh(order)
                item = PurchaseOrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    quantity_ordered=float(quantity),
                    quantity_received=float(quantity) if status == "COMPLETED" else 0,
                    unit_price=float(unit_price),
                    total_price=float(total_amount),
                    status="RECEIVED" if status == "COMPLETED" else "PENDING",
                )
                db.add(item)
        db.commit()

        # Create five seasons of historical demand for district-level forecasting.
        seeded_seasons = [season]
        for year in range(2022, 2027):
            season_code = f"MEHER{year}"
            historical_season = db.query(Season).filter(Season.code == season_code).first()
            if not historical_season:
                start = date(year, 6, 1)
                historical_season = Season(
                    name=f"Meher {year}",
                    code=season_code,
                    year=year,
                    season_number=2,
                    start_date=start,
                    end_date=start + timedelta(days=180),
                    planting_period_start=start + timedelta(days=10),
                    planting_period_end=start + timedelta(days=70),
                    purchasing_period_start=start - timedelta(days=45),
                    purchasing_period_end=start + timedelta(days=120),
                    forecast_deadline_date=start - timedelta(days=20),
                    status="COMPLETED" if year < 2026 else "ACTIVE",
                    is_primary=(year == 2026),
                    is_active=(year == 2026),
                    created_by=admin.id,
                    updated_by=admin.id,
                )
                db.add(historical_season)
                db.commit()
                db.refresh(historical_season)
            seeded_seasons.append(historical_season)

            belg_code = f"BELG{year}"
            belg_season = db.query(Season).filter(Season.code == belg_code).first()
            if not belg_season:
                belg_start = date(year, 2, 1)
                belg_season = Season(
                    name=f"Belg {year}",
                    code=belg_code,
                    year=year,
                    season_number=1,
                    start_date=belg_start,
                    end_date=belg_start + timedelta(days=120),
                    planting_period_start=belg_start + timedelta(days=10),
                    planting_period_end=belg_start + timedelta(days=55),
                    purchasing_period_start=belg_start - timedelta(days=30),
                    purchasing_period_end=belg_start + timedelta(days=90),
                    forecast_deadline_date=belg_start - timedelta(days=15),
                    status="COMPLETED" if year < 2026 else "ACTIVE",
                    is_primary=False,
                    is_active=(year == 2026),
                    created_by=admin.id,
                    updated_by=admin.id,
                )
                db.add(belg_season)
                db.commit()
                db.refresh(belg_season)
            seeded_seasons.append(belg_season)

        district_values = db.query(District).filter(District.deleted_at.is_(None)).all()
        product_values = list(products.values())
        for year_index, historical_season in enumerate(seeded_seasons):
            if historical_season.year == 2026:
                continue
            for district_index, district in enumerate(district_values):
                for product_index, product in enumerate(product_values, start=1):
                    record = db.query(HistoricalDemand).filter(
                        HistoricalDemand.product_id == product.id,
                        HistoricalDemand.season_id == historical_season.id,
                        HistoricalDemand.district_id == district.id,
                    ).first()
                    if not record:
                        growth = 1 + (historical_season.year - 2022) * 0.055
                        quantity = (
                            180
                            + district_index * 45
                            + product_index * 35
                            + (district_index % 5) * 28
                        ) * growth
                        record = HistoricalDemand(
                            product_id=product.id,
                            season_id=historical_season.id,
                            district_id=district.id,
                            quantity_purchased=float(round(quantity, 2)),
                            quantity_used=float(round(quantity * (0.88 + (district_index % 4) * 0.02), 2)),
                            record_date=historical_season.start_date + timedelta(days=product_index * 4),
                            data_source="HISTORICAL_IMPORT",
                            is_verified=True,
                            created_by=admin.id,
                            updated_by=admin.id,
                        )
                        db.add(record)
        db.commit()

        # Detailed purchase payments and supplier performance history.
        supplier_values = list(suppliers.values())
        purchase_orders = db.query(PurchaseOrder).filter(
            PurchaseOrder.order_number.like("SEED-PO-%")
        ).all()
        for index, purchase_order in enumerate(purchase_orders):
            if purchase_order.status == "COMPLETED":
                payment = db.query(SupplierPayment).filter(
                    SupplierPayment.order_id == purchase_order.id
                ).first()
                if not payment:
                    payment = SupplierPayment(
                        order_id=purchase_order.id,
                        payment_date=purchase_order.delivery_date or purchase_order.order_date,
                        amount=float(purchase_order.total_amount),
                        payment_method=["BANK_TRANSFER", "CASH", "MOBILE_MONEY"][index % 3],
                        reference_number=f"SEED-PAY-{index + 1:04d}",
                        status="COMPLETED",
                    )
                    db.add(payment)

        for supplier_index, supplier in enumerate(supplier_values, start=1):
            for month_offset in range(6):
                evaluation_date = today - timedelta(days=30 * month_offset)
                performance = db.query(SupplierPerformance).filter(
                    SupplierPerformance.supplier_id == supplier.id,
                    SupplierPerformance.evaluation_date == evaluation_date,
                ).first()
                if not performance:
                    on_time = 92.0 + supplier_index * 1.2 - month_offset * 0.8
                    quality = 4.1 + supplier_index * 0.12 - month_offset * 0.04
                    performance = SupplierPerformance(
                        supplier_id=supplier.id,
                        evaluation_date=evaluation_date,
                        on_time_delivery_percentage=min(100.0, on_time),
                        quality_score=min(5.0, quality),
                        communication_score=4.0 + supplier_index * 0.1,
                        reliability_score=4.2 + supplier_index * 0.08,
                        overall_score=4.1 + supplier_index * 0.1,
                        notes="Seeded monthly supplier performance evaluation",
                    )
                    db.add(performance)
        db.commit()

        # Inventory balances, movement history, expiration batches, and stock checks.
        seeded_stocks = db.query(InventoryStock).all()
        for stock_index, stock in enumerate(seeded_stocks):
            history = db.query(StockLevelHistory).filter(
                StockLevelHistory.inventory_stock_id == stock.id
            ).count()
            if history == 0:
                quantity = float(stock.quantity_in_stock)
                unit_price = unit_prices.get(
                    next((code for code, product in products.items() if product.id == stock.product_id), ""),
                    2500.0,
                )
                for month_offset in range(6):
                    historical_quantity = quantity * (0.72 + month_offset * 0.055)
                    db.add(StockLevelHistory(
                        inventory_stock_id=stock.id,
                        snapshot_date=datetime.utcnow() - timedelta(days=30 * month_offset),
                        quantity_on_hand=float(round(historical_quantity, 2)),
                        value=float(round(historical_quantity * unit_price, 2)),
                    ))

            transaction_count = db.query(InventoryTransaction).filter(
                InventoryTransaction.inventory_stock_id == stock.id
            ).count()
            if transaction_count == 0:
                unit_price = unit_prices.get(
                    next((code for code, product in products.items() if product.id == stock.product_id), ""),
                    2500.0,
                )
                db.add(InventoryTransaction(
                    product_id=stock.product_id,
                    warehouse_id=stock.warehouse_id,
                    inventory_stock_id=stock.id,
                    transaction_type="IN",
                    quantity=500.0,
                    unit_price=unit_price,
                    total_value=500.0 * unit_price,
                    reference_type="PURCHASE_ORDER",
                    notes="Seeded opening stock receipt",
                    recorded_by=admin.id,
                ))
                db.add(InventoryTransaction(
                    product_id=stock.product_id,
                    warehouse_id=stock.warehouse_id,
                    inventory_stock_id=stock.id,
                    transaction_type="OUT",
                    quantity=120.0,
                    unit_price=unit_price,
                    total_value=120.0 * unit_price,
                    reference_type="DISTRICT_DISPATCH",
                    notes="Seeded district distribution",
                    recorded_by=admin.id,
                ))

            if stock_index % 3 == 0:
                expiration = db.query(InventoryExpiration).filter(
                    InventoryExpiration.inventory_stock_id == stock.id
                ).first()
                if not expiration:
                    db.add(InventoryExpiration(
                        inventory_stock_id=stock.id,
                        batch_number=f"SEED-BATCH-{stock.id:04d}",
                        quantity=75.0,
                        expiration_date=today + timedelta(days=45 + (stock_index % 4) * 30),
                        alert_days=30,
                        is_expired=False,
                    ))
        db.commit()

        for district_index, district in enumerate(district_values):
            for product_index, (product_code, product) in enumerate(products.items(), start=1):
                exists = db.query(HistoricalDemand).filter(
                    HistoricalDemand.product_id == product.id,
                    HistoricalDemand.season_id == season.id,
                    HistoricalDemand.district_id == district.id,
                ).first()
                if not exists:
                    quantity = 180 + district_index * 45 + product_index * 35
                    record = HistoricalDemand(
                        product_id=product.id,
                        season_id=season.id,
                        district_id=district.id,
                        quantity_purchased=float(quantity),
                        quantity_used=float(quantity * 0.92),
                        record_date=today - timedelta(days=30),
                        data_source="SYSTEM_SEED",
                        is_verified=True,
                        created_by=admin.id,
                        updated_by=admin.id,
                    )
                    db.add(record)
                forecast = db.query(Forecast).filter(
                    Forecast.product_id == product.id,
                    Forecast.season_id == season.id,
                    Forecast.district_id == district.id,
                    Forecast.method_id == method.id,
                ).first()
                if not forecast:
                    predicted = 180 + district_index * 45 + product_index * 35
                    forecast = Forecast(
                        product_id=product.id,
                        season_id=season.id,
                        district_id=district.id,
                        method_id=method.id,
                        predicted_quantity=float(predicted * 1.08),
                        confidence_level=0.90,
                        forecast_start_date=today,
                        forecast_end_date=today + timedelta(days=180),
                        status="ACTIVE",
                        created_by=admin.id,
                        updated_by=admin.id,
                    )
                    db.add(forecast)
                    db.flush()
                    actual = float(predicted)
                    mae = abs(actual - float(forecast.predicted_quantity))
                    mape = mae / max(actual, 1) * 100
                    db.add(ForecastAccuracy(
                        forecast_id=forecast.id,
                        actual_quantity=actual,
                        mae=mae,
                        rmse=mae,
                        mape=mape,
                        r_squared=0.82,
                    ))
        db.commit()

        print(
            "Seed complete:",
            f"{len(region_map)} regions,",
            f"{db.query(District).count()} districts,",
            f"{len(products)} products",
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed()
