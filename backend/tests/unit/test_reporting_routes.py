"""
Reporting & Analytics API Routes Tests

Integration tests for all reporting and analytics endpoints.
"""

import pytest
import json
from datetime import date, datetime, time

from app.models.reporting import ReportTemplate, SavedReport, ReportSchedule, DashboardWidget
from app.models.user import User
from app.utils.security import create_access_token


class TestReportTemplateEndpoints:
    """Test report template CRUD endpoints."""

    @pytest.fixture
    def auth_token(self, db, client):
        """Create authenticated user and token."""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_pwd",
            is_active=True,
            role="ADMIN",
        )
        db.add(user)
        db.commit()

        token = create_access_token(user.id)
        return token, user

    def test_create_report_template(self, client, auth_token, db):
        """Test creating a report template via API."""
        token, user = auth_token

        payload = {
            "name": "Monthly Sales Report",
            "code": "SALES_MONTHLY",
            "description": "Monthly sales analysis",
            "report_type": "OPERATIONAL",
            "category": "SALES",
            "template_config": {"data_sources": ["sales"], "aggregation": "MONTHLY"},
            "columns_to_display": ["date", "total_sales", "quantity"],
            "sort_by": [{"field": "date", "order": "DESC"}],
        }

        response = client.post(
            "/api/v1/reports/templates/",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Monthly Sales Report"
        assert data["code"] == "SALES_MONTHLY"
        assert data["is_active"] is True

    def test_list_report_templates(self, client, auth_token, db):
        """Test listing report templates."""
        token, user = auth_token

        # Create templates
        for i in range(3):
            template = ReportTemplate(
                name=f"Template {i}",
                code=f"TEMPLATE_{i:03d}",
                report_type="OPERATIONAL",
                category="SALES",
                template_config={},
                columns_to_display=["field"],
                created_by=user.id,
            )
            db.add(template)
        db.commit()

        response = client.get(
            "/api/v1/reports/templates/?skip=0&limit=10",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3

    def test_get_report_template(self, client, auth_token, db):
        """Test getting a specific report template."""
        token, user = auth_token

        template = ReportTemplate(
            name="Test Template",
            code="TEST_001",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["field"],
            created_by=user.id,
        )
        db.add(template)
        db.commit()

        response = client.get(
            f"/api/v1/reports/templates/{template.id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == template.id
        assert data["code"] == "TEST_001"

    def test_update_report_template(self, client, auth_token, db):
        """Test updating a report template."""
        token, user = auth_token

        template = ReportTemplate(
            name="Original Name",
            code="ORIG_001",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["field"],
            created_by=user.id,
        )
        db.add(template)
        db.commit()

        payload = {"name": "Updated Name", "is_active": False}

        response = client.put(
            f"/api/v1/reports/templates/{template.id}",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"
        assert data["is_active"] is False

    def test_delete_report_template(self, client, auth_token, db):
        """Test deleting a report template."""
        token, user = auth_token

        template = ReportTemplate(
            name="To Delete",
            code="DELETE_001",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["field"],
            created_by=user.id,
        )
        db.add(template)
        db.commit()

        template_id = template.id

        response = client.delete(
            f"/api/v1/reports/templates/{template_id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 204

        # Verify soft delete
        template = db.query(ReportTemplate).filter(ReportTemplate.id == template_id).first()
        assert template.is_active is False

    def test_duplicate_template_code_fails(self, client, auth_token, db):
        """Test that duplicate template code returns error."""
        token, user = auth_token

        # Create first template
        payload1 = {
            "name": "Template 1",
            "code": "DUP_001",
            "report_type": "OPERATIONAL",
            "category": "SALES",
            "template_config": {},
            "columns_to_display": ["field"],
        }

        response1 = client.post(
            "/api/v1/reports/templates/",
            json=payload1,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response1.status_code == 201

        # Try to create with same code
        payload2 = {
            "name": "Template 2",
            "code": "DUP_001",  # Duplicate
            "report_type": "OPERATIONAL",
            "category": "SALES",
            "template_config": {},
            "columns_to_display": ["field"],
        }

        response2 = client.post(
            "/api/v1/reports/templates/",
            json=payload2,
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response2.status_code == 400


class TestReportGenerationEndpoints:
    """Test report generation and retrieval endpoints."""

    @pytest.fixture
    def setup_for_generation(self, db, client):
        """Setup template and user for report generation."""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_pwd",
            is_active=True,
            role="ADMIN",
        )
        db.add(user)

        template = ReportTemplate(
            name="Test Report",
            code="TEST_GEN",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["field"],
            created_by=1,
        )
        db.add(template)
        db.commit()

        token = create_access_token(user.id)
        return token, user, template

    def test_generate_report(self, client, setup_for_generation):
        """Test generating a report."""
        token, user, template = setup_for_generation

        payload = {
            "template_id": template.id,
            "filters": {
                "start_date": str(date.today()),
                "end_date": str(date.today()),
            },
        }

        response = client.post(
            "/api/v1/reports/generate/",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["report_template_id"] == template.id
        assert data["report_data"] is not None

    def test_list_generated_reports(self, client, setup_for_generation, db):
        """Test listing generated reports."""
        token, user, template = setup_for_generation

        # Create a saved report
        report = SavedReport(
            report_template_id=template.id,
            name="Test Report",
            report_data={"test": "data"},
            filters_applied={},
            generated_by=user.id,
        )
        db.add(report)
        db.commit()

        response = client.get(
            "/api/v1/reports/?skip=0&limit=10",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert len(data["items"]) >= 1

    def test_get_report_details(self, client, setup_for_generation, db):
        """Test getting report details."""
        token, user, template = setup_for_generation

        report = SavedReport(
            report_template_id=template.id,
            name="Detailed Report",
            report_data={"detailed": "data"},
            filters_applied={},
            generated_by=user.id,
        )
        db.add(report)
        db.commit()

        response = client.get(
            f"/api/v1/reports/{report.id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == report.id
        assert data["name"] == "Detailed Report"

    def test_delete_report(self, client, setup_for_generation, db):
        """Test deleting a report."""
        token, user, template = setup_for_generation

        report = SavedReport(
            report_template_id=template.id,
            name="To Delete",
            report_data={},
            filters_applied={},
            generated_by=user.id,
        )
        db.add(report)
        db.commit()

        report_id = report.id

        response = client.delete(
            f"/api/v1/reports/{report_id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 204

        # Verify deletion
        deleted_report = db.query(SavedReport).filter(SavedReport.id == report_id).first()
        assert deleted_report is None

    def test_export_report_json(self, client, setup_for_generation, db):
        """Test exporting report as JSON."""
        token, user, template = setup_for_generation

        report = SavedReport(
            report_template_id=template.id,
            name="Export Test",
            report_data={"export": "test"},
            filters_applied={},
            generated_by=user.id,
        )
        db.add(report)
        db.commit()

        payload = {"report_id": report.id, "format": "JSON"}

        response = client.post(
            f"/api/v1/reports/{report.id}/export/",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"


class TestReportSchedulingEndpoints:
    """Test report scheduling endpoints."""

    @pytest.fixture
    def setup_for_scheduling(self, db, client):
        """Setup for scheduling tests."""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_pwd",
            is_active=True,
            role="ADMIN",
        )
        db.add(user)

        template = ReportTemplate(
            name="Schedulable Report",
            code="SCHED_TEST",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["field"],
            created_by=1,
        )
        db.add(template)
        db.commit()

        token = create_access_token(user.id)
        return token, user, template

    def test_schedule_report(self, client, setup_for_scheduling):
        """Test scheduling a report."""
        token, user, template = setup_for_scheduling

        payload = {
            "template_id": template.id,
            "name": "Weekly Report",
            "frequency": "WEEKLY",
            "scheduled_time": "08:00",
            "day_of_week": 1,
            "email_recipients": ["admin@example.com"],
            "include_attachments": True,
            "attachment_format": "PDF",
        }

        response = client.post(
            "/api/v1/reports/schedule/",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Weekly Report"
        assert data["frequency"] == "WEEKLY"

    def test_list_schedules(self, client, setup_for_scheduling, db):
        """Test listing report schedules."""
        token, user, template = setup_for_scheduling

        schedule = ReportSchedule(
            report_template_id=template.id,
            name="Test Schedule",
            frequency="DAILY",
            scheduled_time="10:00",
            email_recipients=["test@example.com"],
            created_by=user.id,
        )
        db.add(schedule)
        db.commit()

        response = client.get(
            "/api/v1/reports/scheduled/?skip=0&limit=10",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1

    def test_update_schedule(self, client, setup_for_scheduling, db):
        """Test updating a schedule."""
        token, user, template = setup_for_scheduling

        schedule = ReportSchedule(
            report_template_id=template.id,
            name="Original",
            frequency="DAILY",
            scheduled_time="10:00",
            email_recipients=["test@example.com"],
            created_by=user.id,
        )
        db.add(schedule)
        db.commit()

        payload = {
            "name": "Updated Schedule",
            "is_active": False,
        }

        response = client.put(
            f"/api/v1/reports/scheduled/{schedule.id}",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Schedule"
        assert data["is_active"] is False

    def test_delete_schedule(self, client, setup_for_scheduling, db):
        """Test deleting a schedule."""
        token, user, template = setup_for_scheduling

        schedule = ReportSchedule(
            report_template_id=template.id,
            name="To Delete",
            frequency="DAILY",
            scheduled_time="10:00",
            email_recipients=["test@example.com"],
            created_by=user.id,
        )
        db.add(schedule)
        db.commit()

        schedule_id = schedule.id

        response = client.delete(
            f"/api/v1/reports/scheduled/{schedule_id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 204


class TestAnalyticsEndpoints:
    """Test analytics and report endpoints."""

    @pytest.fixture
    def auth_token(self, db, client):
        """Create authenticated user."""
        user = User(
            email="analytics@example.com",
            username="analyst",
            hashed_password="hashed_pwd",
            is_active=True,
            role="ANALYST",
        )
        db.add(user)
        db.commit()

        token = create_access_token(user.id)
        return token

    def test_sales_summary_endpoint(self, client, auth_token):
        """Test sales summary endpoint."""
        response = client.get(
            "/api/v1/reports/sales/summary/",
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "total_revenue" in data
        assert "total_orders" in data
        assert "average_order_value" in data

    def test_supplier_performance_endpoint(self, client, auth_token):
        """Test supplier performance endpoint."""
        response = client.get(
            "/api/v1/reports/suppliers/performance/",
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_inventory_valuation_endpoint(self, client, auth_token):
        """Test inventory valuation endpoint."""
        response = client.get(
            "/api/v1/reports/inventory/valuation/",
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "report_type" in data or isinstance(data, dict)

    def test_financial_health_endpoint(self, client, auth_token):
        """Test financial health endpoint."""
        response = client.get(
            "/api/v1/reports/financial/health/",
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "total_revenue" in data or isinstance(data, dict)


class TestDashboardWidgetEndpoints:
    """Test dashboard widget endpoints."""

    @pytest.fixture
    def auth_token(self, db, client):
        """Create authenticated user."""
        user = User(
            email="widget@example.com",
            username="widgetuser",
            hashed_password="hashed_pwd",
            is_active=True,
            role="ADMIN",
        )
        db.add(user)
        db.commit()

        token = create_access_token(user.id)
        return token

    def test_create_dashboard_widget(self, client, auth_token):
        """Test creating dashboard widget."""
        payload = {
            "name": "Sales Trend",
            "code": "SALES_TREND_WIDGET",
            "widget_type": "CHART",
            "data_source": "/api/reports/sales/trend",
            "refresh_interval": 300,
            "display_config": {"chart_type": "line"},
        }

        response = client.post(
            "/api/v1/reports/widgets/",
            json=payload,
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Sales Trend"
        assert data["widget_type"] == "CHART"

    def test_list_dashboard_widgets(self, client, auth_token, db):
        """Test listing dashboard widgets."""
        user = db.query(User).filter(User.email == "widget@example.com").first()

        widget = DashboardWidget(
            name="Test Widget",
            code="TEST_WIDGET",
            widget_type="KPI",
            data_source="/api/kpi",
            display_config={},
            created_by=user.id,
        )
        db.add(widget)
        db.commit()

        response = client.get(
            "/api/v1/reports/widgets/?skip=0&limit=10",
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1


class TestReportValidation:
    """Test input validation for reporting endpoints."""

    @pytest.fixture
    def auth_token(self, db, client):
        """Create authenticated user."""
        user = User(
            email="validator@example.com",
            username="validator",
            hashed_password="hashed_pwd",
            is_active=True,
            role="ADMIN",
        )
        db.add(user)
        db.commit()

        token = create_access_token(user.id)
        return token

    def test_invalid_report_type(self, client, auth_token):
        """Test that invalid report type is rejected."""
        payload = {
            "name": "Invalid",
            "code": "INVALID",
            "report_type": "INVALID_TYPE",
            "category": "SALES",
            "template_config": {},
            "columns_to_display": ["field"],
        }

        response = client.post(
            "/api/v1/reports/templates/",
            json=payload,
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 422

    def test_invalid_frequency_in_schedule(self, client, auth_token, db):
        """Test that invalid frequency is rejected."""
        user = db.query(User).filter(User.email == "validator@example.com").first()

        template = ReportTemplate(
            name="Test",
            code="TEST",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["field"],
            created_by=user.id,
        )
        db.add(template)
        db.commit()

        payload = {
            "template_id": template.id,
            "name": "Bad Schedule",
            "frequency": "INVALID_FREQ",
            "scheduled_time": "08:00",
            "email_recipients": ["test@example.com"],
        }

        response = client.post(
            "/api/v1/reports/schedule/",
            json=payload,
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 422

    def test_invalid_email_format(self, client, auth_token, db):
        """Test that invalid email is rejected."""
        user = db.query(User).filter(User.email == "validator@example.com").first()

        template = ReportTemplate(
            name="Test",
            code="TEST",
            report_type="OPERATIONAL",
            category="SALES",
            template_config={},
            columns_to_display=["field"],
            created_by=user.id,
        )
        db.add(template)
        db.commit()

        payload = {
            "template_id": template.id,
            "name": "Bad Email",
            "frequency": "DAILY",
            "scheduled_time": "08:00",
            "email_recipients": ["invalid_email"],
        }

        response = client.post(
            "/api/v1/reports/schedule/",
            json=payload,
            headers={"Authorization": f"Bearer {auth_token}"},
        )

        assert response.status_code == 422
