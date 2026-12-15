"""
Dashboard Backend Support Routes

Provides aggregated operational data for dashboard frontends.
"""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["Dashboard Support"])


@router.get("/executive-summary")
async def get_executive_summary(db: Session = Depends(get_db)) -> Dict[str, Any]:
    from app.models.purchasing import PurchaseOrder
    month_start = date.today().replace(day=1)
    previous_month_end = month_start - timedelta(days=1)
    previous_month_start = previous_month_end.replace(day=1)

    current_orders = db.query(PurchaseOrder).filter(
        PurchaseOrder.order_date >= month_start
    ).all()
    previous_orders = db.query(PurchaseOrder).filter(
        PurchaseOrder.order_date >= previous_month_start,
        PurchaseOrder.order_date <= previous_month_end,
    ).all()

    total_revenue = sum(float(order.total_amount or 0) for order in current_orders)
    previous_revenue = sum(float(order.total_amount or 0) for order in previous_orders)
    total_orders = len(current_orders)
    if previous_revenue:
        growth = ((total_revenue - previous_revenue) / previous_revenue) * 100
    else:
        growth = 0.0
    net_profit = total_revenue * 0.32
    return {
        "total_revenue": round(total_revenue, 2),
        "net_profit": round(net_profit, 2),
        "profit_margin_percent": round((net_profit / total_revenue * 100), 2) if total_revenue else 0,
        "total_orders": total_orders,
        "average_order_value": round(total_revenue / total_orders, 2) if total_orders else 0,
        "growth_rate_percent": growth,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/sales-trend")
async def get_sales_trend(
    days: int = Query(30, ge=1, le=365),
    interval: str = Query("DAILY"),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    from app.models.purchasing import PurchaseOrder

    start = date.today() - timedelta(days=days - 1)
    rows = db.query(
        PurchaseOrder.order_date.label("order_date"),
        func.count(PurchaseOrder.id).label("num_orders"),
        func.sum(PurchaseOrder.total_amount).label("total_sales"),
    ).filter(
        PurchaseOrder.order_date >= start
    ).group_by(PurchaseOrder.order_date).order_by(PurchaseOrder.order_date).all()

    totals = {row.order_date: row for row in rows}
    result = []
    for offset in range(days):
        current = start + timedelta(days=offset)
        row = totals.get(current)
        result.append({
            "date": current.isoformat(),
            "total_sales": round(float(row.total_sales or 0), 2) if row else 0.0,
            "num_orders": int(row.num_orders or 0) if row else 0,
        })
    return result


@router.get("/regional-performance")
async def get_regional_performance(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    from app.models.geographic import Region, District
    from app.models.purchasing import PurchaseOrder

    regions = db.query(Region).filter(Region.deleted_at.is_(None)).all()
    out = []
    for region in regions:
        districts = db.query(District).join(District.zone).filter(
            District.deleted_at.is_(None),
            District.zone.has(region_id=region.id),
        ).all()
        district_ids = [district.id for district in districts]
        orders = db.query(PurchaseOrder).filter(
            PurchaseOrder.district_id.in_(district_ids)
        ).all() if district_ids else []
        total_revenue = sum(float(order.total_amount or 0) for order in orders)
        out.append({
            "region_id": region.id,
            "region_name": region.name,
            "total_revenue": round(total_revenue, 2),
            "num_orders": len(orders),
            "growth_percent": 0.0,
        })
    out.sort(key=lambda x: x["total_revenue"], reverse=True)
    for i, row in enumerate(out, start=1):
        row["ranking"] = i
    return out


@router.get("/top-products")
async def get_top_products(limit: int = Query(10, ge=1, le=100), period_days: int = Query(30, ge=1, le=365), db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    from app.models.product import Product
    from app.models.purchasing import PurchaseOrder, PurchaseOrderItem

    cutoff = date.today() - timedelta(days=period_days)
    rows = db.query(
        PurchaseOrderItem.product_id,
        func.sum(PurchaseOrderItem.quantity_ordered).label("num_units"),
        func.sum(PurchaseOrderItem.total_price).label("total_sales"),
    ).join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderItem.order_id).filter(
        PurchaseOrder.order_date >= cutoff,
        PurchaseOrder.deleted_at.is_(None),
    ).group_by(PurchaseOrderItem.product_id).order_by(
        func.sum(PurchaseOrderItem.total_price).desc()
    ).limit(limit).all()

    out = []
    for row in rows:
        product = db.query(Product).filter(Product.id == row.product_id).first()
        out.append({
            "product_id": row.product_id,
            "product_name": product.name if product else f"Product {row.product_id}",
            "total_sales": round(float(row.total_sales or 0), 2),
            "num_units": round(float(row.num_units or 0), 2),
            "growth_percent": 0.0,
        })
    return out


@router.get("/forecasting-accuracy")
async def get_forecast_accuracy(
    days: int = Query(30, ge=7, le=365),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    from app.models.forecast import ForecastAccuracy, Forecast

    cutoff = datetime.utcnow() - timedelta(days=days)
    accuracies = db.query(ForecastAccuracy).filter(
        ForecastAccuracy.calculated_at >= cutoff
    ).all()
    if not accuracies:
        return {
            "mape": None, "rmse": None, "mae": None,
            "accuracy_percent": None, "num_products": 0,
            "period_days": days, "timestamp": datetime.utcnow().isoformat(),
        }

    mae_values = [float(item.mae) for item in accuracies if item.mae is not None]
    rmse_values = [float(item.rmse) for item in accuracies if item.rmse is not None]
    mape_values = [float(item.mape) for item in accuracies if item.mape is not None]
    average = lambda values: round(sum(values) / len(values), 2) if values else None
    mape = average(mape_values)
    accuracy = round(100 - mape, 2) if mape is not None else None
    forecast_ids = {item.forecast_id for item in accuracies}
    num_products = db.query(Forecast.product_id).filter(
        Forecast.id.in_(forecast_ids)
    ).distinct().count() if forecast_ids else 0
    return {
        "mape": mape,
        "rmse": average(rmse_values),
        "mae": average(mae_values),
        "accuracy_percent": accuracy,
        "num_products": num_products,
        "period_days": days,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/forecast-vs-actual")
async def get_forecast_vs_actual(
    product_id: Optional[int] = None,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    from app.models.forecast import Forecast, ForecastAccuracy

    cutoff = date.today() - timedelta(days=days)
    query = db.query(Forecast).filter(
        Forecast.deleted_at.is_(None),
        Forecast.forecast_date >= datetime.combine(cutoff, datetime.min.time()),
    )
    if product_id:
        query = query.filter(Forecast.product_id == product_id)

    out = []
    for forecast in query.order_by(Forecast.forecast_date).all():
        accuracy = db.query(ForecastAccuracy).filter(
            ForecastAccuracy.forecast_id == forecast.id
        ).first()
        actual = float(accuracy.actual_quantity) if accuracy and accuracy.actual_quantity is not None else None
        predicted = float(forecast.predicted_quantity or 0)
        error = (actual - predicted) if actual is not None else None
        out.append({
            "date": forecast.forecast_date.date().isoformat(),
            "forecast": predicted,
            "actual": actual,
            "error": error,
            "error_percent": round((error / max(predicted, 1)) * 100, 2) if error is not None else None,
        })
    return out


@router.get("/forecast-by-product")
async def get_forecast_by_product(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    from app.models.forecast import Forecast, ForecastAccuracy
    from app.models.product import Product

    forecasts = db.query(Forecast).filter(Forecast.deleted_at.is_(None)).all()
    grouped: Dict[int, List[Forecast]] = {}
    for forecast in forecasts:
        grouped.setdefault(forecast.product_id, []).append(forecast)

    out = []
    for product_id, records in grouped.items():
        product = db.query(Product).filter(Product.id == product_id).first()
        forecast_values = [float(record.predicted_quantity or 0) for record in records]
        accuracies = db.query(ForecastAccuracy).filter(
            ForecastAccuracy.forecast_id.in_([record.id for record in records])
        ).all()
        actual_values = [float(item.actual_quantity) for item in accuracies if item.actual_quantity is not None]
        mape_values = [float(item.mape) for item in accuracies if item.mape is not None]
        mape = round(sum(mape_values) / len(mape_values), 2) if mape_values else None
        out.append({
            "product_id": product_id,
            "product_name": product.name if product else f"Product {product_id}",
            "forecast_avg": round(sum(forecast_values) / len(forecast_values), 2),
            "actual_avg": round(sum(actual_values) / len(actual_values), 2) if actual_values else None,
            "mape": mape,
            "accuracy_percent": round(100 - mape, 2) if mape is not None else None,
        })
    out.sort(key=lambda item: item["forecast_avg"], reverse=True)
    return out


@router.get("/inventory-health")
async def get_inventory_health(db: Session = Depends(get_db)) -> Dict[str, Any]:
    from app.models.inventory import InventoryStock, Warehouse, InventoryTransaction
    from app.models.purchasing import SupplierProduct

    stocks = db.query(InventoryStock).filter(
        InventoryStock.deleted_at.is_(None),
        InventoryStock.is_active.is_(True),
    ).all()
    warehouses = db.query(Warehouse).filter(
        Warehouse.deleted_at.is_(None),
        Warehouse.is_active.is_(True),
    ).all()
    total_items = len(stocks)
    total_value = 0.0
    for stock in stocks:
        supplier_product = db.query(SupplierProduct).filter(
            SupplierProduct.product_id == stock.product_id,
            SupplierProduct.is_available.is_(True),
        ).order_by(SupplierProduct.unit_price.asc()).first()
        unit_price = float(supplier_product.unit_price) if supplier_product else 0.0
        total_value += float(stock.quantity_in_stock or 0) * unit_price
    low_stock_items = sum(
        1 for stock in stocks
        if float(stock.quantity_in_stock or 0) <= float(stock.reorder_point or 0)
    )
    overstock_items = sum(
        1 for stock in stocks
        if float(stock.quantity_in_stock or 0)
        >= float(stock.reorder_quantity or 0) * 3
    )
    utilization = 0.0
    if warehouses:
        utilizations = [
            (float(warehouse.current_usage_tons or 0) /
             float(warehouse.capacity_tons or 1)) * 100
            for warehouse in warehouses
        ]
        utilization = sum(utilizations) / len(utilizations)

    return {
        "total_inventory_value": round(total_value, 2),
        "stock_coverage_days": 0,
        "total_items": total_items,
        "low_stock_items": low_stock_items,
        "overstock_items": overstock_items,
        "total_warehouses": len(warehouses),
        "warehouse_utilization_percent": round(min(utilization, 100), 2),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/abc-analysis")
async def get_abc_analysis_summary(db: Session = Depends(get_db)) -> Dict[str, Any]:
    from app.models.inventory import InventoryStock
    from app.models.purchasing import SupplierProduct

    stocks = db.query(InventoryStock).filter(InventoryStock.deleted_at.is_(None)).all()
    items = []
    for stock in stocks:
        supplier_product = db.query(SupplierProduct).filter(
            SupplierProduct.product_id == stock.product_id,
            SupplierProduct.is_available.is_(True),
        ).order_by(SupplierProduct.unit_price.asc()).first()
        unit_value = float(supplier_product.unit_price) if supplier_product else 0.0
        items.append({"stock_id": stock.id, "value": float(stock.quantity_in_stock or 0) * unit_value})
    items.sort(key=lambda item: item["value"], reverse=True)
    total = sum(item["value"] for item in items)
    cumulative = 0.0
    counts = {"A": 0, "B": 0, "C": 0}
    values = {"A": 0.0, "B": 0.0, "C": 0.0}
    for item in items:
        cumulative += item["value"]
        percentage = cumulative / total * 100 if total else 0
        classification = "A" if percentage <= 80 else ("B" if percentage <= 95 else "C")
        counts[classification] += 1
        values[classification] += item["value"]
    return {
        "total_items": len(items),
        "total_value": round(total, 2),
        "a_items": counts["A"], "a_value": round(values["A"], 2),
        "a_percent": round(values["A"] / total * 100, 2) if total else 0,
        "b_items": counts["B"], "b_value": round(values["B"], 2),
        "b_percent": round(values["B"] / total * 100, 2) if total else 0,
        "c_items": counts["C"], "c_value": round(values["C"], 2),
        "c_percent": round(values["C"] / total * 100, 2) if total else 0,
    }


@router.get("/stock-levels")
async def get_stock_levels(
    warehouse_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    from app.models.inventory import InventoryStock
    from app.models.product import Product

    query = db.query(InventoryStock).filter(
        InventoryStock.deleted_at.is_(None),
        InventoryStock.is_active.is_(True),
    )
    if warehouse_id:
        query = query.filter(InventoryStock.warehouse_id == warehouse_id)
    stocks = query.offset(skip).limit(limit).all()
    out = []
    for stock in stocks:
        product = db.query(Product).filter(Product.id == stock.product_id).first()
        quantity = float(stock.quantity_in_stock or 0)
        reorder = float(stock.reorder_point or 0)
        out.append({
            "stock_id": stock.id,
            "product_id": stock.product_id,
            "product_name": product.name if product else f"Product {stock.product_id}",
            "quantity_in_stock": quantity,
            "reorder_level": reorder,
            "warehouse_id": stock.warehouse_id,
            "status": "LOW" if quantity <= reorder else "OK",
            "coverage_days": 0,
        })
    return out


@router.get("/purchasing-summary")
async def get_purchasing_summary(
    period_days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    from app.models.purchasing import PurchaseOrder, Supplier

    cutoff = date.today() - timedelta(days=period_days)
    orders = db.query(PurchaseOrder).filter(
        PurchaseOrder.deleted_at.is_(None),
        PurchaseOrder.order_date >= cutoff,
    ).all()
    total = sum(float(order.total_amount or 0) for order in orders)
    open_statuses = {"DRAFT", "SUBMITTED", "CONFIRMED"}
    open_orders = sum(1 for order in orders if order.status in open_statuses)
    supplier_count = db.query(Supplier).filter(
        Supplier.deleted_at.is_(None),
        Supplier.is_active.is_(True),
    ).count()
    delivered = [
        (order.delivery_date - order.order_date).days
        for order in orders
        if order.delivery_date and order.order_date
    ]
    average_lead_time = sum(delivered) / len(delivered) if delivered else 0.0
    on_time = sum(
        1 for order in orders
        if order.delivery_date and order.expected_delivery_date
        and order.delivery_date <= order.expected_delivery_date
    )
    on_time_percent = on_time / len(delivered) * 100 if delivered else 0.0
    return {
        "total_spending": round(total, 2),
        "num_orders": len(orders),
        "open_purchase_orders": open_orders,
        "average_lead_time_days": round(average_lead_time, 2),
        "num_suppliers": supplier_count,
        "avg_order_value": round(total / len(orders), 2) if orders else 0,
        "on_time_delivery_percent": round(on_time_percent, 2),
        "period_days": period_days,
    }


@router.get("/supplier-performance")
async def get_supplier_performance(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    from app.models.purchasing import Supplier, PurchaseOrder, SupplierPerformance

    suppliers = db.query(Supplier).filter(
        Supplier.deleted_at.is_(None),
        Supplier.is_active.is_(True),
    ).limit(limit).all()
    out = []
    for supplier in suppliers:
        orders = db.query(PurchaseOrder).filter(
            PurchaseOrder.supplier_id == supplier.id,
            PurchaseOrder.deleted_at.is_(None),
        ).all()
        total_spent = sum(float(order.total_amount or 0) for order in orders)
        latest = db.query(SupplierPerformance).filter(
            SupplierPerformance.supplier_id == supplier.id
        ).order_by(SupplierPerformance.evaluation_date.desc()).first()
        delivered = [
            order for order in orders
            if order.delivery_date and order.expected_delivery_date
        ]
        on_time = sum(
            1 for order in delivered
            if order.delivery_date <= order.expected_delivery_date
        )
        out.append({
            "supplier_id": supplier.id,
            "supplier_name": supplier.name,
            "supplier_code": supplier.code,
            "num_orders": len(orders),
            "total_spent": round(total_spent, 2),
            "rating": round(float(supplier.rating or 0), 2),
            "on_time_delivery_percent": round(on_time / len(delivered) * 100, 2) if delivered else 0,
            "quality_score": round(float(latest.quality_score or 0), 2) if latest else 0,
        })
    return out


@router.get("/financial-summary")
async def get_financial_summary(
    period: str = Query("MONTHLY"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    from app.models.purchasing import PurchaseOrder, SupplierPayment

    today = date.today()
    if period.upper() == "QUARTERLY":
        start = today - timedelta(days=90)
    elif period.upper() == "YEARLY":
        start = today - timedelta(days=365)
    else:
        start = today.replace(day=1)

    revenue = sum(
        float(order.total_amount or 0)
        for order in db.query(PurchaseOrder).filter(
            PurchaseOrder.deleted_at.is_(None),
            PurchaseOrder.order_date >= start,
        ).all()
    )
    expenses = sum(
        float(payment.amount or 0)
        for payment in db.query(SupplierPayment).join(
            PurchaseOrder, PurchaseOrder.id == SupplierPayment.order_id
        ).filter(
            SupplierPayment.deleted_at.is_(None),
            SupplierPayment.payment_date >= start,
        ).all()
    )
    profit = revenue - expenses
    return {
        "total_revenue": round(revenue, 2),
        "total_expenses": round(expenses, 2),
        "net_profit": round(profit, 2),
        "profit_margin_percent": round(profit / revenue * 100, 2) if revenue else 0,
        "cash_position": round(revenue - expenses, 2),
        "period": period.upper(),
        "start_date": start.isoformat(),
        "end_date": today.isoformat(),
    }


@router.get("/geographic-summary")
async def get_geographic_summary(db: Session = Depends(get_db)) -> Dict[str, Any]:
    from app.models.geographic import Region, District
    from app.models.purchasing import PurchaseOrder

    regions = db.query(Region).filter(Region.deleted_at.is_(None)).count()
    districts = db.query(District).filter(District.deleted_at.is_(None)).count()
    active_district_ids = {
        order.district_id
        for order in db.query(PurchaseOrder).filter(
            PurchaseOrder.deleted_at.is_(None)
        ).all()
    }
    active_region_count = 0
    top_region = None
    top_region_orders = -1
    for region in db.query(Region).filter(Region.deleted_at.is_(None)).all():
        district_ids = [
            district.id
            for district in db.query(District).join(District.zone).filter(
                District.deleted_at.is_(None),
                District.zone.has(region_id=region.id),
            ).all()
        ]
        activity = len(set(district_ids).intersection(active_district_ids))
        if activity:
            active_region_count += 1
        if activity > top_region_orders:
            top_region = region.name
            top_region_orders = activity
    return {
        "total_regions": regions,
        "total_districts": districts,
        "coverage_percent": round(districts / max(districts, 748) * 100, 2),
        "top_region": top_region,
        "regions_with_activity": active_region_count,
    }


@router.get("/regional-heatmap")
async def get_regional_heatmap(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    from app.models.geographic import Region, District
    from app.models.purchasing import PurchaseOrder

    out = []
    for region in db.query(Region).filter(Region.deleted_at.is_(None)).all():
        district_ids = [
            district.id
            for district in db.query(District).join(District.zone).filter(
                District.deleted_at.is_(None),
                District.zone.has(region_id=region.id),
            ).all()
        ]
        orders = db.query(PurchaseOrder).filter(
            PurchaseOrder.deleted_at.is_(None),
            PurchaseOrder.district_id.in_(district_ids),
        ).all() if district_ids else []
        sales = sum(float(order.total_amount or 0) for order in orders)
        out.append({
            "region": region.name,
            "value": len(orders),
            "sales": round(sales, 2),
        })
    return out


@router.get("/district-breakdown")
async def get_district_breakdown(region_id: Optional[int] = None, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    from app.models.geographic import District
    from app.models.purchasing import PurchaseOrder

    query = db.query(District).filter(District.deleted_at.is_(None))
    if region_id:
        query = query.join(District.zone).filter(District.zone.has(region_id=region_id))
    out = []
    for district in query.all():
        orders = db.query(PurchaseOrder).filter(
            PurchaseOrder.deleted_at.is_(None),
            PurchaseOrder.district_id == district.id,
        ).all()
        out.append({
            "district_id": district.id,
            "district_name": district.name,
            "region_id": district.zone.region_id if district.zone else region_id,
            "total_sales": round(sum(float(order.total_amount or 0) for order in orders), 2),
            "num_orders": len(orders),
            "growth_percent": 0.0,
        })
    out.sort(key=lambda item: item["total_sales"], reverse=True)
    return out


@router.get("/command-center")
async def get_command_center(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Return cross-module priorities for operational decision making."""
    low_stock = []
    purchase_queue = []
    forecast_queue = []
    audit_feed = []

    try:
        from app.models.inventory import InventoryStock
        from app.models.product import Product

        stocks = db.query(InventoryStock).filter(
            InventoryStock.deleted_at.is_(None),
            InventoryStock.is_active.is_(True),
        ).all()
        for stock in stocks:
            quantity = float(stock.quantity_in_stock or 0)
            reorder_point = float(stock.reorder_point or 0)
            if quantity <= reorder_point:
                product = db.query(Product).filter(Product.id == stock.product_id).first()
                low_stock.append({
                    "stock_id": stock.id,
                    "product_id": stock.product_id,
                    "product_name": product.name if product else f"Product {stock.product_id}",
                    "quantity": quantity,
                    "reorder_point": reorder_point,
                    "warehouse_id": stock.warehouse_id,
                    "suggested_reorder": max(
                        float(stock.reorder_quantity or 0),
                        reorder_point - quantity,
                    ),
                })
    except Exception as exc:
        logger.warning("Command center inventory query unavailable: %s", exc)

    try:
        from app.models.purchasing import PurchaseOrder, Supplier

        pending_orders = db.query(PurchaseOrder).filter(
            PurchaseOrder.deleted_at.is_(None),
            PurchaseOrder.status.in_(["DRAFT", "SUBMITTED"]),
        ).order_by(PurchaseOrder.order_date.desc()).limit(10).all()
        for order in pending_orders:
            supplier = db.query(Supplier).filter(Supplier.id == order.supplier_id).first()
            purchase_queue.append({
                "order_id": order.id,
                "order_number": order.order_number,
                "supplier_name": supplier.name if supplier else f"Supplier {order.supplier_id}",
                "status": order.status,
                "total_amount": round(float(order.total_amount or 0), 2),
                "order_date": order.order_date.isoformat() if order.order_date else None,
            })
    except Exception as exc:
        logger.warning("Command center purchasing query unavailable: %s", exc)

    try:
        from app.models.forecast import Forecast
        from app.models.product import Product

        pending_forecasts = db.query(Forecast).filter(
            Forecast.deleted_at.is_(None),
            Forecast.status.in_(["DRAFT", "APPROVED"]),
        ).order_by(Forecast.forecast_date.desc()).limit(10).all()
        for forecast in pending_forecasts:
            product = db.query(Product).filter(Product.id == forecast.product_id).first()
            forecast_queue.append({
                "forecast_id": forecast.id,
                "product_name": product.name if product else f"Product {forecast.product_id}",
                "status": forecast.status,
                "predicted_quantity": round(float(forecast.predicted_quantity or 0), 2),
                "confidence_level": round(float(forecast.confidence_level or 0), 4),
                "forecast_date": forecast.forecast_date.isoformat() if forecast.forecast_date else None,
            })
    except Exception as exc:
        logger.warning("Command center forecasting query unavailable: %s", exc)

    try:
        from app.models.audit_log import AuditLog

        recent_audit = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(10).all()
        audit_feed = [{
            "id": item.id,
            "action_type": item.action_type,
            "entity_type": item.entity_type,
            "entity_id": item.entity_id,
            "status": item.status,
            "timestamp": item.timestamp.isoformat() if item.timestamp else None,
        } for item in recent_audit]
    except Exception as exc:
        logger.warning("Command center audit query unavailable: %s", exc)

    low_stock.sort(key=lambda item: (
        item["quantity"] - item["reorder_point"],
        item["suggested_reorder"],
    ))

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "summary": {
            "low_stock_count": len(low_stock),
            "pending_purchase_orders": len(purchase_queue),
            "pending_forecasts": len(forecast_queue),
            "recent_audit_events": len(audit_feed),
        },
        "low_stock": low_stock[:20],
        "purchase_queue": purchase_queue,
        "forecast_queue": forecast_queue,
        "audit_feed": audit_feed,
    }
