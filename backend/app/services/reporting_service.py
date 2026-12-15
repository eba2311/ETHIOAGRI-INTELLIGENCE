"""
Reporting & Analytics Services

Report generation, scheduling, and analytics aggregation for business intelligence.
"""

import logging
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, timedelta, time
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
import json
from io import BytesIO

from app.models import (
    ReportTemplate,
    SavedReport,
    ReportSchedule,
    ReportExecution,
    AnalyticsCache,
    DashboardWidget,
    PurchaseOrder,
    Supplier,
    InventoryStock,
    Warehouse,
    Product,
    District,
    HistoricalDemand,
    BudgetAllocation,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    DuplicateRecordError,
    OperationNotAllowedError,
)

logger = logging.getLogger(__name__)


class ReportService:
    """Service for generating and managing reports."""

    @staticmethod
    def _normalize_filters(filters: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize date filters to Python date objects."""
        normalized = dict(filters or {})
        for key in ("start_date", "end_date"):
            value = normalized.get(key)
            if isinstance(value, str):
                try:
                    normalized[key] = date.fromisoformat(value)
                except ValueError:
                    raise ValidationError(f"Invalid {key}: expected YYYY-MM-DD")
        return normalized

    @staticmethod
    def create_template(
        db: Session,
        name: str,
        code: str,
        report_type: str,
        category: str,
        config: Dict[str, Any],
        user_id: int,
    ) -> ReportTemplate:
        """Create a new report template."""
        logger.info(f"Creating report template: {code}")

        # Check for duplicate
        existing = db.query(ReportTemplate).filter(ReportTemplate.code == code).first()
        if existing:
            raise DuplicateRecordError(f"Report template with code {code} already exists")

        template = ReportTemplate(
            name=name,
            code=code,
            report_type=report_type,
            category=category,
            template_config=config,
            columns_to_display=config.get("columns", []),
            created_by=user_id,
        )
        db.add(template)
        db.flush()
        logger.info(f"Report template {template.id} created")
        return template

    @staticmethod
    def generate_report(
        db: Session,
        template_id: int,
        filters: Dict[str, Any],
        user_id: int,
    ) -> SavedReport:
        """Generate a report from template."""
        logger.info(f"Generating report from template {template_id}")

        template = db.query(ReportTemplate).filter(ReportTemplate.id == template_id).first()
        if not template:
            raise ResourceNotFoundError(f"Report template {template_id} not found")

        start_time = datetime.utcnow()

        try:
            filters = ReportService._normalize_filters(filters)
            # Generate report data based on template type
            report_data = ReportService._generate_data(db, template, filters)

            # Calculate summary
            summary = ReportService._calculate_summary(report_data)
            serializable_filters = {
                key: value.isoformat() if isinstance(value, (date, datetime)) else value
                for key, value in filters.items()
            }

            # Create saved report
            saved_report = SavedReport(
                report_template_id=template_id,
                name=f"{template.name} - {start_time.strftime('%Y-%m-%d %H:%M')}",
                report_data=report_data,
                summary=summary,
                filters_applied=serializable_filters,
                start_date=filters.get("start_date"),
                end_date=filters.get("end_date"),
                generated_by=user_id,
                generation_time=(datetime.utcnow() - start_time).total_seconds(),
            )
            db.add(saved_report)
            db.flush()

            logger.info(f"Report {saved_report.id} generated successfully")
            return saved_report
        except Exception as e:
            logger.error(f"Error generating report: {str(e)}")
            raise

    @staticmethod
    def export_report(
        db: Session,
        report_id: int,
        format: str,  # PDF, EXCEL, CSV, JSON
    ) -> bytes:
        """Export a report to specified format."""
        logger.info(f"Exporting report {report_id} as {format}")
        format_value = getattr(format, "value", str(format))
        format_value = str(format_value).split(".")[-1].upper()

        report = db.query(SavedReport).filter(SavedReport.id == report_id).first()
        if not report:
            raise ResourceNotFoundError(f"Report {report_id} not found")

        # Convert report data to specified format
        if format_value == "JSON":
            return json.dumps(report.report_data).encode()
        elif format_value == "CSV":
            return ReportService._to_csv(report.report_data)
        elif format_value == "EXCEL":
            return ReportService._to_excel(report.report_data)
        elif format_value == "PDF":
            return ReportService._to_pdf(report.report_data)
        else:
            raise ValidationError(f"Unsupported export format: {format}")

    @staticmethod
    def schedule_report(
        db: Session,
        template_id: int,
        name: str,
        frequency: str,
        scheduled_time: str,
        email_recipients: List[str],
        user_id: int,
    ) -> ReportSchedule:
        """Schedule a report for automatic generation."""
        logger.info(f"Scheduling report from template {template_id}")

        template = db.query(ReportTemplate).filter(ReportTemplate.id == template_id).first()
        if not template:
            raise ResourceNotFoundError(f"Report template {template_id} not found")

        # Validate frequency
        valid_frequencies = ["DAILY", "WEEKLY", "MONTHLY", "QUARTERLY", "YEARLY"]
        if frequency not in valid_frequencies:
            raise ValidationError(f"Invalid frequency: {frequency}")

        schedule = ReportSchedule(
            report_template_id=template_id,
            name=name,
            frequency=frequency,
            scheduled_time=time.fromisoformat(scheduled_time),
            email_recipients=email_recipients,
            created_by=user_id,
        )
        db.add(schedule)
        db.flush()

        logger.info(f"Report schedule {schedule.id} created")
        return schedule

    @staticmethod
    def _generate_data(
        db: Session,
        template: ReportTemplate,
        filters: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate report data based on template."""
        report_type = template.report_type
        category = template.category

        if category == "SALES":
            return ReportService._generate_sales_report(db, filters)
        elif category == "SUPPLIER":
            return ReportService._generate_supplier_report(db, filters)
        elif category == "INVENTORY":
            return ReportService._generate_inventory_report(db, filters)
        elif category == "FINANCIAL":
            return ReportService._generate_financial_report(db, filters)
        else:
            raise ValidationError(f"Unknown report category: {category}")

    @staticmethod
    def _generate_sales_report(db: Session, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate sales analysis report."""
        start_date = filters.get("start_date", date.today() - timedelta(days=30))
        end_date = filters.get("end_date", date.today())

        # Aggregate sales data
        orders = db.query(PurchaseOrder).filter(
            and_(
                PurchaseOrder.created_at >= start_date,
                PurchaseOrder.created_at <= end_date,
                PurchaseOrder.status == "COMPLETED",
            )
        ).all()

        total_revenue = sum(o.total_amount for o in orders)
        total_orders = len(orders)
        average_order = total_revenue / total_orders if total_orders > 0 else 0

        return {
            "report_type": "SALES",
            "period": f"{start_date} to {end_date}",
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "average_order_value": average_order,
            "orders_detail": [
                {
                    "order_number": o.order_number,
                    "supplier_id": o.supplier_id,
                    "amount": o.total_amount,
                    "date": o.created_at.isoformat(),
                }
                for o in orders
            ],
        }

    @staticmethod
    def _generate_supplier_report(db: Session, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate supplier performance report."""
        suppliers = db.query(Supplier).filter(Supplier.is_active == True).all()

        supplier_metrics = []
        for supplier in suppliers:
            orders = db.query(PurchaseOrder).filter(
                PurchaseOrder.supplier_id == supplier.id
            ).all()
            total_spent = sum(o.total_amount for o in orders)

            supplier_metrics.append({
                "supplier_id": supplier.id,
                "name": supplier.name,
                "code": supplier.code,
                "rating": supplier.rating,
                "total_orders": len(orders),
                "total_spent": total_spent,
            })

        return {
            "report_type": "SUPPLIER",
            "total_suppliers": len(suppliers),
            "suppliers": supplier_metrics,
        }

    @staticmethod
    def _generate_inventory_report(db: Session, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate inventory analysis report."""
        warehouses = db.query(Warehouse).filter(Warehouse.is_active == True).all()

        warehouse_metrics = []
        total_value = 0

        for warehouse in warehouses:
            stocks = db.query(InventoryStock).filter(
                InventoryStock.warehouse_id == warehouse.id
            ).all()
            warehouse_value = sum(s.quantity_in_stock * 100 for s in stocks)  # Assuming unit price of 100
            total_value += warehouse_value

            warehouse_metrics.append({
                "warehouse_id": warehouse.id,
                "name": warehouse.name,
                "products": len(stocks),
                "total_stock_value": warehouse_value,
                "capacity_used": warehouse.current_usage_tons,
                "capacity_total": warehouse.capacity_tons,
            })

        return {
            "report_type": "INVENTORY",
            "total_warehouses": len(warehouses),
            "total_stock_value": total_value,
            "warehouses": warehouse_metrics,
        }

    @staticmethod
    def _generate_financial_report(db: Session, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate financial analysis report."""
        start_date = filters.get("start_date", date.today() - timedelta(days=90))
        end_date = filters.get("end_date", date.today())

        # Aggregate financial data
        completed_orders = db.query(PurchaseOrder).filter(
            and_(
                PurchaseOrder.created_at >= start_date,
                PurchaseOrder.created_at <= end_date,
                PurchaseOrder.status == "COMPLETED",
            )
        ).all()

        total_revenue = sum(o.total_amount for o in completed_orders)
        total_expenses = sum(o.total_amount for o in completed_orders)  # Simplified
        profit = total_revenue - total_expenses

        return {
            "report_type": "FINANCIAL",
            "period": f"{start_date} to {end_date}",
            "total_revenue": total_revenue,
            "total_expenses": total_expenses,
            "profit": profit,
            "profit_margin": (profit / total_revenue * 100) if total_revenue > 0 else 0,
        }

    @staticmethod
    def _calculate_summary(data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate summary statistics."""
        summary = {}
        
        for key, value in data.items():
            if isinstance(value, (int, float)):
                summary[f"{key}_total"] = value
        
        return summary

    @staticmethod
    def _to_csv(data: Dict[str, Any]) -> bytes:
        """Convert report data to CSV."""
        # Simplified CSV conversion
        lines = []
        for key, value in data.items():
            lines.append(f"{key},{value}")
        return "\n".join(lines).encode()

    @staticmethod
    def _to_excel(data: Dict[str, Any]) -> bytes:
        """Convert report data to Excel."""
        # Simplified Excel conversion (would use openpyxl)
        return BytesIO(json.dumps(data).encode()).getvalue()

    @staticmethod
    def _to_pdf(data: Dict[str, Any]) -> bytes:
        """Convert report data to PDF."""
        # Simplified PDF conversion (would use ReportLab)
        return BytesIO(json.dumps(data).encode()).getvalue()


class AnalyticsService:
    """Service for analytics and aggregation."""

    @staticmethod
    def perform_abc_analysis(
        db: Session,
        filters: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Perform ABC analysis on inventory."""
        logger.info("Performing ABC analysis")

        stocks = db.query(InventoryStock).all()

        # Calculate value for each product
        product_values = []
        total_value = 0

        for stock in stocks:
            value = stock.quantity_in_stock * 100  # Assuming unit price
            total_value += value
            product_values.append({
                "stock_id": stock.id,
                "product_id": stock.product_id,
                "value": value,
            })

        # Sort by value
        product_values.sort(key=lambda x: x["value"], reverse=True)

        # Calculate percentages and classify
        classified = []
        cumulative_value = 0

        for item in product_values:
            cumulative_value += item["value"]
            percentage = (cumulative_value / total_value * 100) if total_value > 0 else 0

            if percentage <= 80:
                classification = "A"
            elif percentage <= 95:
                classification = "B"
            else:
                classification = "C"

            item["classification"] = classification
            item["cumulative_percentage"] = percentage
            classified.append(item)

        return classified

    @staticmethod
    def perform_xyz_analysis(
        db: Session,
        filters: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Perform XYZ analysis on consumption patterns."""
        logger.info("Performing XYZ analysis")

        import statistics

        query = db.query(HistoricalDemand).filter(HistoricalDemand.deleted_at.is_(None))
        product_id = filters.get("product_id")
        district_id = filters.get("district_id")
        if product_id:
            query = query.filter(HistoricalDemand.product_id == product_id)
        if district_id:
            query = query.filter(HistoricalDemand.district_id == district_id)

        records = query.all()
        grouped: Dict[int, List[float]] = {}
        for record in records:
            grouped.setdefault(record.product_id, []).append(float(record.quantity_purchased or 0))

        results = []
        for pid, quantities in grouped.items():
            if len(quantities) < 2:
                classification = "Z"
                coefficient_of_variation = 100.0
            else:
                mean = statistics.mean(quantities)
                standard_deviation = statistics.pstdev(quantities)
                coefficient_of_variation = (
                    (standard_deviation / mean * 100) if mean else 100.0
                )
                if coefficient_of_variation < 10:
                    classification = "X"
                elif coefficient_of_variation < 25:
                    classification = "Y"
                else:
                    classification = "Z"

            product = db.query(Product).filter(Product.id == pid).first()
            results.append({
                "product_id": pid,
                "product_name": product.name if product else f"Product {pid}",
                "observation_count": len(quantities),
                "average_quantity": round(statistics.mean(quantities), 2),
                "coefficient_of_variation": round(coefficient_of_variation, 2),
                "classification": classification,
            })

        return sorted(results, key=lambda item: item["coefficient_of_variation"])

    @staticmethod
    def calculate_variance_analysis(
        db: Session,
        filters: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Calculate budget variance analysis."""
        logger.info("Calculating variance analysis")
        query = db.query(BudgetAllocation).filter(BudgetAllocation.deleted_at.is_(None))
        season_id = filters.get("season_id")
        district_id = filters.get("district_id")
        if season_id:
            query = query.filter(BudgetAllocation.season_id == season_id)
        if district_id:
            query = query.filter(BudgetAllocation.district_id == district_id)

        allocations = query.all()
        allocated = sum(float(item.allocated_budget or 0) for item in allocations)
        spent = sum(float(item.spent_amount or 0) for item in allocations)
        variance = spent - allocated
        variance_percent = (variance / allocated * 100) if allocated else 0.0

        return {
            "allocation_count": len(allocations),
            "allocated_budget": round(allocated, 2),
            "spent_amount": round(spent, 2),
            "variance": round(variance, 2),
            "variance_percent": round(variance_percent, 2),
            "status": "OVER_BUDGET" if variance > 0 else "WITHIN_BUDGET",
        }
