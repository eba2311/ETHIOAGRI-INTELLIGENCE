"""
Reporting & Analytics Service Tests

Unit tests for report generation, scheduling, and analytics functionality.
"""

import pytest
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session

from app.services.reporting_service import ReportService, AnalyticsService
from app.models.reporting import (
    ReportTemplate,
    SavedReport,
    ReportSchedule,
    DashboardWidget,
    AnalyticsCache,
)
from app.models.purchasing import PurchaseOrder, Supplier
from app.models.inventory import Warehouse, InventoryStock
from app.models.product import Product, Category
from app.models.user import User
from app.exceptions import DuplicateRecordError, ResourceNotFoundError, ValidationError


class TestReportTemplateService:
    """Test report template creation and management."""

    def test_create_report_template_success(self, db: Session):
        """Test successful creation of report template."""
        template_config = {"data_sources": ["sales"], "aggregation": "MONTHLY"}
        columns = ["date", "total_sales", "quantity"]

        template = ReportService.create_template(
            db=db,
            name="Monthly Sales Report",
            code="SALES_MONTHLY",
            report_type="OPERATIONAL",
            category="SALES",
            config=template_config,
            user_id=1,
        )

        assert template is not None
        assert template.name == "Monthly Sales Report"
        assert template.code == "SALES_MONTHLY"
        assert template.report_type == "OPERATIONAL"
        assert template.category == "SALES"
        assert template.is_active is True

    def test_create_duplicate_template_fails(self, db: Session):
        """Test that duplicate template code raises error."""
        template_config = {"data_sources": ["sales"]}

        # Create first template
        ReportService.create_template(
            db=db,
            name="Sales Report",
            code="SALES_001",
            report_type="OPERATIONAL",
            category="SALES",
            config=template_config,
            user_id=1,
        )

        # Try to create duplicate
        with pytest.raises(DuplicateRecordError):
            ReportService.create_template(
                db=db,
                name="Another Sales Report",
                code="SALES_001",  # Same code
                report_type="OPERATIONAL",
                category="SALES",
                config=template_config,
                user_id=1,
            )


class TestReportGeneration:
    """Test report generation functionality."""

    @pytest.fixture
    def setup_template_and_data(self, db: Session):
        """Setup test template and sample data."""
        # Create user
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_pwd",
            is_active=True,
        )
        db.add(user)

        # Create template
        template = ReportTemplate(
            name="Sales Report",
            code="SALES_TEST",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={"data_sources": ["sales"]},
            columns_to_display=["date", "total_sales"],
            created_by=user.id,
        )
        db.add(template)

        # Create supplier
        supplier = Supplier(
            name="Test Supplier",
            code="SUPP001",
            phone="1234567890",
            is_active=True,
        )
        db.add(supplier)

        db.flush()
        return user, template, supplier

    def test_generate_sales_report(self, db: Session, setup_template_and_data):
        """Test sales report generation."""
        user, template, supplier = setup_template_and_data

        # Create purchase orders
        for i in range(5):
            po = PurchaseOrder(
                order_number=f"PO-{i:03d}",
                supplier_id=supplier.id,
                total_amount=1000 + (i * 100),
                status="COMPLETED",
                created_by=user.id,
            )
            db.add(po)

        db.commit()

        filters = {
            "start_date": date.today() - timedelta(days=30),
            "end_date": date.today(),
        }

        report = ReportService.generate_report(
            db=db,
            template_id=template.id,
            filters=filters,
            user_id=user.id,
        )

        assert report is not None
        assert report.report_template_id == template.id
        assert report.report_data is not None
        assert report.generation_time >= 0

    def test_generate_report_missing_template(self, db: Session):
        """Test that generating report with missing template raises error."""
        with pytest.raises(ResourceNotFoundError):
            ReportService.generate_report(
                db=db,
                template_id=9999,  # Non-existent
                filters={},
                user_id=1,
            )

    def test_generate_report_calculates_summary(self, db: Session, setup_template_and_data):
        """Test that report generation calculates summary statistics."""
        user, template, supplier = setup_template_and_data

        # Create orders
        po = PurchaseOrder(
            order_number="PO-001",
            supplier_id=supplier.id,
            total_amount=5000,
            status="COMPLETED",
            created_by=user.id,
        )
        db.add(po)
        db.commit()

        report = ReportService.generate_report(
            db=db,
            template_id=template.id,
            filters={},
            user_id=user.id,
        )

        assert report.summary is not None
        assert isinstance(report.summary, dict)


class TestReportExport:
    """Test report export functionality."""

    @pytest.fixture
    def setup_saved_report(self, db: Session):
        """Setup a saved report for export testing."""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_pwd",
            is_active=True,
        )
        db.add(user)

        template = ReportTemplate(
            name="Export Test",
            code="EXPORT_TEST",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["date", "amount"],
            created_by=user.id,
        )
        db.add(template)
        db.flush()

        report = SavedReport(
            report_template_id=template.id,
            name="Test Report",
            report_data={"test": "data"},
            filters_applied={},
            generated_by=user.id,
        )
        db.add(report)
        db.commit()

        return report

    def test_export_to_json(self, db: Session, setup_saved_report):
        """Test JSON export."""
        report = setup_saved_report

        export_data = ReportService.export_report(
            db=db,
            report_id=report.id,
            format="JSON",
        )

        assert export_data is not None
        assert isinstance(export_data, bytes)

    def test_export_to_csv(self, db: Session, setup_saved_report):
        """Test CSV export."""
        report = setup_saved_report

        export_data = ReportService.export_report(
            db=db,
            report_id=report.id,
            format="CSV",
        )

        assert export_data is not None
        assert isinstance(export_data, bytes)

    def test_export_invalid_format(self, db: Session, setup_saved_report):
        """Test that invalid export format raises error."""
        report = setup_saved_report

        with pytest.raises(ValidationError):
            ReportService.export_report(
                db=db,
                report_id=report.id,
                format="INVALID_FORMAT",
            )

    def test_export_nonexistent_report(self, db: Session):
        """Test that exporting non-existent report raises error."""
        with pytest.raises(ResourceNotFoundError):
            ReportService.export_report(
                db=db,
                report_id=9999,
                format="JSON",
            )


class TestReportScheduling:
    """Test report scheduling functionality."""

    @pytest.fixture
    def setup_template_for_scheduling(self, db: Session):
        """Setup template for scheduling tests."""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_pwd",
            is_active=True,
        )
        db.add(user)

        template = ReportTemplate(
            name="Scheduled Report",
            code="SCHED_TEST",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["date"],
            created_by=user.id,
        )
        db.add(template)
        db.commit()

        return template, user

    def test_schedule_report_success(self, db: Session, setup_template_for_scheduling):
        """Test successful report scheduling."""
        template, user = setup_template_for_scheduling

        schedule = ReportService.schedule_report(
            db=db,
            template_id=template.id,
            name="Weekly Sales Report",
            frequency="WEEKLY",
            scheduled_time="08:00",
            email_recipients=["admin@example.com"],
            user_id=user.id,
        )

        assert schedule is not None
        assert schedule.name == "Weekly Sales Report"
        assert schedule.frequency == "WEEKLY"
        assert schedule.is_active is True

    def test_schedule_report_invalid_frequency(self, db: Session, setup_template_for_scheduling):
        """Test that invalid frequency raises error."""
        template, user = setup_template_for_scheduling

        with pytest.raises(ValidationError):
            ReportService.schedule_report(
                db=db,
                template_id=template.id,
                name="Invalid Schedule",
                frequency="INVALID",  # Invalid frequency
                scheduled_time="08:00",
                email_recipients=["admin@example.com"],
                user_id=user.id,
            )

    def test_schedule_report_multiple_recipients(self, db: Session, setup_template_for_scheduling):
        """Test scheduling with multiple email recipients."""
        template, user = setup_template_for_scheduling

        recipients = ["admin@example.com", "manager@example.com", "analyst@example.com"]

        schedule = ReportService.schedule_report(
            db=db,
            template_id=template.id,
            name="Multi-recipient Report",
            frequency="MONTHLY",
            scheduled_time="09:00",
            email_recipients=recipients,
            user_id=user.id,
        )

        assert schedule.email_recipients == recipients


class TestABCAnalysis:
    """Test ABC inventory analysis."""

    @pytest.fixture
    def setup_inventory_data(self, db: Session):
        """Setup inventory data for ABC analysis."""
        # Create category
        category = Category(
            name="Grains",
            description="Grain products",
            is_active=True,
        )
        db.add(category)

        # Create products with different values
        products = []
        for i, value in enumerate([50, 40, 30, 20, 10, 5, 3, 2]):
            product = Product(
                name=f"Product {i}",
                code=f"PROD{i:03d}",
                category_id=1,
                is_active=True,
            )
            db.add(product)
            products.append(product)

        # Create warehouse
        warehouse = Warehouse(
            name="Main Warehouse",
            code="WH001",
            location="Addis Ababa",
            capacity_tons=1000,
            is_active=True,
        )
        db.add(warehouse)
        db.flush()

        # Create inventory stocks
        for i, product in enumerate(products):
            stock = InventoryStock(
                warehouse_id=warehouse.id,
                product_id=product.id,
                quantity_in_stock=100 + i,
                unit_of_measure="KG",
                reorder_point=20,
                reorder_quantity=50,
                is_active=True,
            )
            db.add(stock)

        db.commit()
        return warehouse

    def test_abc_analysis_classification(self, db: Session, setup_inventory_data):
        """Test ABC analysis produces correct classifications."""
        filters = {}

        result = AnalyticsService.perform_abc_analysis(db, filters)

        assert result is not None
        assert len(result) > 0

        # Check classifications
        a_items = [item for item in result if item["classification"] == "A"]
        b_items = [item for item in result if item["classification"] == "B"]
        c_items = [item for item in result if item["classification"] == "C"]

        # Should have items in all three classes
        assert len(a_items) > 0
        assert len(b_items) + len(c_items) > 0

    def test_abc_analysis_cumulative_percentage(self, db: Session, setup_inventory_data):
        """Test ABC analysis calculates cumulative percentages."""
        filters = {}

        result = AnalyticsService.perform_abc_analysis(db, filters)

        # First item should have cumulative percentage > 0
        assert result[0]["cumulative_percentage"] > 0

        # Percentages should be increasing
        for i in range(1, len(result)):
            assert result[i]["cumulative_percentage"] >= result[i - 1]["cumulative_percentage"]


class TestAnalyticsCache:
    """Test analytics caching functionality."""

    def test_cache_creation(self, db: Session):
        """Test analytics cache creation."""
        cache = AnalyticsCache(
            cache_key="TEST_KEY",
            cache_type="AGGREGATION",
            cached_data={"test": "data"},
            expires_at=datetime.utcnow() + timedelta(hours=1),
        )
        db.add(cache)
        db.commit()

        retrieved = db.query(AnalyticsCache).filter(AnalyticsCache.cache_key == "TEST_KEY").first()

        assert retrieved is not None
        assert retrieved.cache_key == "TEST_KEY"
        assert retrieved.cache_type == "AGGREGATION"

    def test_cache_expiration_check(self, db: Session):
        """Test cache expiration timestamp."""
        future_time = datetime.utcnow() + timedelta(hours=1)

        cache = AnalyticsCache(
            cache_key="EXPIRING_KEY",
            cache_type="COMPUTATION",
            cached_data={},
            expires_at=future_time,
        )
        db.add(cache)
        db.commit()

        retrieved = db.query(AnalyticsCache).filter(
            AnalyticsCache.cache_key == "EXPIRING_KEY"
        ).first()

        assert retrieved.expires_at > datetime.utcnow()


class TestDashboardWidget:
    """Test dashboard widget configuration."""

    def test_create_dashboard_widget(self, db: Session):
        """Test dashboard widget creation."""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_pwd",
            is_active=True,
        )
        db.add(user)
        db.flush()

        widget = DashboardWidget(
            name="Sales Trend Chart",
            code="SALES_TREND",
            widget_type="CHART",
            data_source="/api/reports/sales/trend",
            display_config={"chart_type": "line", "colors": ["#FF6B6B"]},
            created_by=user.id,
        )
        db.add(widget)
        db.commit()

        retrieved = db.query(DashboardWidget).filter(DashboardWidget.code == "SALES_TREND").first()

        assert retrieved is not None
        assert retrieved.widget_type == "CHART"
        assert retrieved.is_active is True

    def test_widget_refresh_interval(self, db: Session):
        """Test widget refresh interval configuration."""
        widget = DashboardWidget(
            name="Real-time KPI",
            code="KPI_REALTIME",
            widget_type="KPI",
            data_source="/api/kpi",
            display_config={},
            refresh_interval=30,  # 30 seconds
        )
        db.add(widget)
        db.commit()

        retrieved = db.query(DashboardWidget).filter(DashboardWidget.code == "KPI_REALTIME").first()

        assert retrieved.refresh_interval == 30


class TestReportDataGeneration:
    """Test various report data generation methods."""

    @pytest.fixture
    def setup_complete_data(self, db: Session):
        """Setup complete data for report generation testing."""
        # Create user
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_pwd",
            is_active=True,
        )
        db.add(user)

        # Create category
        category = Category(
            name="Test Category",
            description="Category",
            is_active=True,
        )
        db.add(category)

        # Create products
        product = Product(
            name="Test Product",
            code="PROD001",
            category_id=1,
            is_active=True,
        )
        db.add(product)

        # Create supplier
        supplier = Supplier(
            name="Test Supplier",
            code="SUPP001",
            phone="1234567890",
            is_active=True,
        )
        db.add(supplier)

        # Create warehouse
        warehouse = Warehouse(
            name="Test Warehouse",
            code="WH001",
            location="Addis Ababa",
            capacity_tons=1000,
            is_active=True,
        )
        db.add(warehouse)

        db.commit()
        return user, category, product, supplier, warehouse

    def test_sales_report_data(self, db: Session, setup_complete_data):
        """Test sales report data generation."""
        user, category, product, supplier, warehouse = setup_complete_data

        # Create purchase orders
        for i in range(3):
            po = PurchaseOrder(
                order_number=f"PO-{i:03d}",
                supplier_id=supplier.id,
                total_amount=1000 + (i * 100),
                status="COMPLETED",
                created_by=user.id,
            )
            db.add(po)

        db.commit()

        filters = {}
        report_data = ReportService._generate_sales_report(db, filters)

        assert report_data["report_type"] == "SALES"
        assert report_data["total_revenue"] > 0
        assert report_data["total_orders"] == 3

    def test_supplier_report_data(self, db: Session, setup_complete_data):
        """Test supplier report data generation."""
        user, category, product, supplier, warehouse = setup_complete_data

        filters = {}
        report_data = ReportService._generate_supplier_report(db, filters)

        assert report_data["report_type"] == "SUPPLIER"
        assert report_data["total_suppliers"] >= 1

    def test_inventory_report_data(self, db: Session, setup_complete_data):
        """Test inventory report data generation."""
        user, category, product, supplier, warehouse = setup_complete_data

        # Create inventory stock
        stock = InventoryStock(
            warehouse_id=warehouse.id,
            product_id=product.id,
            quantity_in_stock=100,
            unit_of_measure="KG",
            reorder_point=20,
            reorder_quantity=50,
            is_active=True,
        )
        db.add(stock)
        db.commit()

        filters = {}
        report_data = ReportService._generate_inventory_report(db, filters)

        assert report_data["report_type"] == "INVENTORY"
        assert report_data["total_warehouses"] >= 1
        assert report_data["total_stock_value"] >= 0

    def test_financial_report_data(self, db: Session, setup_complete_data):
        """Test financial report data generation."""
        user, category, product, supplier, warehouse = setup_complete_data

        filters = {}
        report_data = ReportService._generate_financial_report(db, filters)

        assert report_data["report_type"] == "FINANCIAL"
        assert "total_revenue" in report_data
        assert "total_expenses" in report_data
        assert "profit" in report_data
        assert "profit_margin" in report_data


class TestReportSummaryCalculation:
    """Test report summary calculations."""

    def test_summary_calculation(self):
        """Test summary calculation from report data."""
        data = {
            "total_revenue": 100000,
            "total_orders": 50,
            "average_order": 2000,
        }

        summary = ReportService._calculate_summary(data)

        assert "total_revenue_total" in summary
        assert summary["total_revenue_total"] == 100000

    def test_summary_with_nested_data(self):
        """Test summary calculation with nested data."""
        data = {
            "period": "2024-01-01 to 2024-12-31",
            "total_value": 500000,
            "nested": {"should_not": "appear"},
        }

        summary = ReportService._calculate_summary(data)

        assert "total_value_total" in summary
        assert summary["total_value_total"] == 500000
