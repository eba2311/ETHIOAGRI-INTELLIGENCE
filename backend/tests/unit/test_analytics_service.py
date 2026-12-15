"""
Advanced Analytics Service Tests — Phase 13

Tests: demand forecasting, anomaly detection,
customer segmentation, and model registry.
"""

import math
import pytest
from datetime import date, timedelta

from app.models.analytics import AnomalyEvent, CustomerSegment, MLModel
from app.models.inventory import InventoryStock, Warehouse
from app.models.product import Product, Category
from app.models.purchasing import PurchaseOrder, Supplier
from app.models.user import User
from app.services.analytics_service import (
    AnomalyDetectionService,
    DemandForecastService,
    ModelRegistryService,
    SegmentationService,
    _mape,
    _mean,
    _rmse,
    _std,
)


# ==================== Statistical helper tests ====================

class TestStatHelpers:
    def test_mean_empty(self):
        assert _mean([]) == 0.0

    def test_mean_values(self):
        assert _mean([2.0, 4.0, 6.0]) == pytest.approx(4.0)

    def test_std_single(self):
        assert _std([5.0]) == 0.0

    def test_std_values(self):
        # Stdev of [2,4,6] = 2
        assert _std([2.0, 4.0, 6.0]) == pytest.approx(2.0)

    def test_mape_zero_actual(self):
        # actuals with zero should be skipped
        result = _mape([0.0, 100.0], [0.0, 110.0])
        assert result == pytest.approx(10.0)

    def test_mape_perfect(self):
        assert _mape([100.0, 200.0], [100.0, 200.0]) == pytest.approx(0.0)

    def test_rmse_perfect(self):
        assert _rmse([10.0, 20.0], [10.0, 20.0]) == pytest.approx(0.0)

    def test_rmse_nonzero(self):
        # errors = [2, 2] → rmse = 2
        assert _rmse([10.0, 20.0], [8.0, 18.0]) == pytest.approx(2.0)


# ==================== DemandForecastService ====================

class TestDemandForecastService:
    @pytest.fixture
    def populated_db(self, db):
        """Setup minimal data for forecasting tests."""
        user = User(email="fc@test.com", username="fc", hashed_password="x", is_active=True)
        db.add(user)
        cat  = Category(name="Grains", is_active=True)
        db.add(cat)
        db.flush()

        supp = Supplier(name="S1", code="S001", phone="1234567890", is_active=True)
        db.add(supp)
        db.flush()

        # Create 15 completed purchase orders spread over 15 days
        for i in range(15):
            po = PurchaseOrder(
                order_number=f"FC-PO-{i:04d}",
                supplier_id=supp.id,
                total_amount=1000.0 + i * 50,
                status="COMPLETED",
                created_by=user.id,
            )
            db.add(po)
        db.commit()
        return user

    def test_forecast_returns_correct_horizon(self, db, populated_db):
        result = DemandForecastService.forecast_product(db, 1, horizon_days=14)
        assert len(result["forecasts"]) == 14

    def test_forecast_has_confidence_intervals(self, db, populated_db):
        result = DemandForecastService.forecast_product(db, 1, horizon_days=7)
        for point in result["forecasts"]:
            assert "lower_bound" in point
            assert "upper_bound" in point
            assert point["lower_bound"] <= point["forecast"] <= point["upper_bound"]

    def test_forecast_dates_are_future(self, db, populated_db):
        result = DemandForecastService.forecast_product(db, 1, horizon_days=5)
        today = str(date.today())
        for point in result["forecasts"]:
            assert point["date"] > today

    def test_accuracy_evaluation_returns_metrics(self, db, populated_db):
        result = DemandForecastService.evaluate_accuracy(db, lookback_days=14)
        assert "mape" in result
        assert "rmse"  in result
        assert "mae"   in result
        assert "accuracy_pct" in result
        assert 0 <= result["accuracy_pct"] <= 100

    def test_ses_forecast_flat_signal(self):
        """SES of a flat series should reproduce the constant."""
        from app.services.analytics_service import DemandForecastService
        history = [100.0] * 20
        result  = DemandForecastService._ses_forecast(history, alpha=0.3, horizon=5)
        for v in result:
            assert v == pytest.approx(100.0, abs=1e-6)

    def test_forecast_all_products_returns_list(self, db, populated_db):
        from app.models.product import Product
        p = Product(name="Teff", code="TEFF01", category_id=1, is_active=True)
        db.add(p)
        db.commit()
        result = DemandForecastService.forecast_all_products(db, horizon_days=7)
        assert isinstance(result, list)


# ==================== AnomalyDetectionService ====================

class TestAnomalyDetectionService:
    @pytest.fixture
    def db_with_demand(self, db):
        user = User(email="ad@test.com", username="ad", hashed_password="x", is_active=True)
        db.add(user)
        supp = Supplier(name="S2", code="S002", phone="9876543210", is_active=True)
        db.add(supp)
        db.flush()

        # Normal orders
        for i in range(30):
            po = PurchaseOrder(
                order_number=f"AD-PO-{i:04d}",
                supplier_id=supp.id,
                total_amount=1000.0,
                status="COMPLETED",
                created_by=user.id,
            )
            db.add(po)

        # One massive spike
        spike = PurchaseOrder(
            order_number="AD-SPIKE-0001",
            supplier_id=supp.id,
            total_amount=50000.0,   # huge outlier
            status="COMPLETED",
            created_by=user.id,
        )
        db.add(spike)
        db.commit()
        return user

    def test_detect_demand_anomalies_returns_list(self, db, db_with_demand):
        result = AnomalyDetectionService.detect_demand_anomalies(db, lookback_days=90)
        assert isinstance(result, list)

    def test_detect_inventory_anomalies_returns_list(self, db):
        result = AnomalyDetectionService.detect_inventory_anomalies(db)
        assert isinstance(result, list)

    def test_inventory_anomalies_flagged_correctly(self, db):
        """Add extreme outlier stock item — should be flagged."""
        cat  = Category(name="Cat", is_active=True)
        db.add(cat)
        wh   = Warehouse(name="WH", code="WH99", location="Addis Ababa", capacity_tons=1000, is_active=True)
        db.add(wh)
        db.flush()

        # Normal items
        for i in range(10):
            p = Product(name=f"P{i}", code=f"CODE{i}", category_id=cat.id, is_active=True)
            db.add(p)
            db.flush()
            s = InventoryStock(
                warehouse_id=wh.id, product_id=p.id,
                quantity_in_stock=100, unit_of_measure="KG",
                reorder_point=20, reorder_quantity=50, is_active=True
            )
            db.add(s)

        # Outlier
        p_out = Product(name="Outlier", code="OUT01", category_id=cat.id, is_active=True)
        db.add(p_out)
        db.flush()
        s_out = InventoryStock(
            warehouse_id=wh.id, product_id=p_out.id,
            quantity_in_stock=99999, unit_of_measure="KG",
            reorder_point=20, reorder_quantity=50, is_active=True
        )
        db.add(s_out)
        db.commit()

        anomalies = AnomalyDetectionService.detect_inventory_anomalies(db)
        entity_ids = [a["stock_id"] for a in anomalies]
        assert s_out.id in entity_ids

    def test_save_anomaly_persists(self, db):
        event = AnomalyDetectionService.save_anomaly(
            db,
            entity_type="product",
            entity_id=1,
            anomaly_type="demand_spike",
            severity="HIGH",
            anomaly_score=3.5,
            expected_value=1000.0,
            actual_value=5000.0,
            description="Unusual demand spike detected",
        )
        db.commit()
        stored = db.query(AnomalyEvent).filter(AnomalyEvent.id == event.id).first()
        assert stored is not None
        assert stored.severity == "HIGH"
        assert stored.is_resolved is False


# ==================== SegmentationService ====================

class TestSegmentationService:
    @pytest.fixture
    def db_with_products(self, db):
        cat = Category(name="Grains", is_active=True)
        db.add(cat)
        db.flush()
        for i in range(8):
            p = Product(name=f"Prod{i}", code=f"PR{i:02d}", category_id=cat.id, is_active=True)
            db.add(p)
        db.commit()

    def test_segmentation_creates_segment(self, db, db_with_products):
        segment = SegmentationService.segment_products(db, num_clusters=3)
        db.commit()
        assert segment.id > 0
        assert segment.num_clusters == 3

    def test_all_products_assigned_to_cluster(self, db, db_with_products):
        segment = SegmentationService.segment_products(db, num_clusters=2)
        db.commit()
        from app.models.product import Product
        products = db.query(Product).filter(Product.is_active == True).all()
        member_entity_ids = {m.entity_id for m in segment.members}
        for p in products:
            assert p.id in member_entity_ids

    def test_cluster_ids_in_range(self, db, db_with_products):
        k = 3
        segment = SegmentationService.segment_products(db, num_clusters=k)
        db.commit()
        for m in segment.members:
            assert 0 <= m.cluster_id < k


# ==================== ModelRegistryService ====================

class TestModelRegistryService:
    def test_register_model(self, db):
        model = ModelRegistryService.register(
            db,
            name="demand_ses",
            version="1.0",
            model_type="ses",
            metrics={"mape": 8.5, "rmse": 125.3},
        )
        db.commit()
        assert model.id > 0
        assert model.is_active is False   # not active by default

    def test_activate_model(self, db):
        m = ModelRegistryService.register(
            db, "demand_ses", "1.1", "ses", {"mape": 7.0}
        )
        db.commit()
        ModelRegistryService.activate(db, m.id)
        db.commit()
        stored = db.query(MLModel).filter(MLModel.id == m.id).first()
        assert stored.is_active is True

    def test_activate_deactivates_siblings(self, db):
        m1 = ModelRegistryService.register(db, "shared_model", "1.0", "ses", {})
        db.commit()
        ModelRegistryService.activate(db, m1.id)
        db.commit()

        m2 = ModelRegistryService.register(db, "shared_model", "2.0", "ses", {})
        db.commit()
        ModelRegistryService.activate(db, m2.id)
        db.commit()

        stored_m1 = db.query(MLModel).filter(MLModel.id == m1.id).first()
        stored_m2 = db.query(MLModel).filter(MLModel.id == m2.id).first()
        assert stored_m1.is_active is False
        assert stored_m2.is_active is True

    def test_record_evaluation(self, db):
        m = ModelRegistryService.register(db, "eval_model", "1.0", "arima", {"mape": 5.0})
        db.commit()
        evaluation = ModelRegistryService.record_evaluation(
            db, m.id, {"mape": 5.5, "rmse": 100.0}, drift_score=0.1
        )
        db.commit()
        assert evaluation.id > 0
        assert evaluation.trigger_retrain is False   # drift < 0.3

    def test_high_drift_triggers_retrain(self, db):
        m = ModelRegistryService.register(db, "drift_model", "1.0", "prophet", {})
        db.commit()
        evaluation = ModelRegistryService.record_evaluation(
            db, m.id, {"mape": 25.0}, drift_score=0.45   # > 0.3
        )
        db.commit()
        assert evaluation.trigger_retrain is True
