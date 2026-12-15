"""
Mobile API integration tests — Phase 12/14.

These exercise the authenticated mobile endpoints end-to-end through the test
client, including the low-stock inventory query that mobile clients rely on.
"""


def _create_stock(db, product_id):
    from app.models.inventory import InventoryStock, Warehouse

    warehouse = Warehouse(
        name="Test Warehouse",
        code="TST-WH",
        location="Addis Ababa",
        capacity_tons=1000,
        current_usage_tons=10,
        is_active=True,
    )
    db.add(warehouse)
    db.flush()

    stock = InventoryStock(
        product_id=product_id,
        warehouse_id=warehouse.id,
        quantity_in_stock=2,
        unit_of_measure="BAGS",
        reorder_point=10,
        reorder_quantity=50,
        is_active=True,
    )
    db.add(stock)
    db.commit()
    return stock


class TestMobileEndpoints:
    def test_quick_summary_requires_auth(self, client):
        response = client.get("/api/v1/mobile/quick-summary")
        assert response.status_code in (401, 403)

    def test_quick_summary_reports_low_stock(
        self, client, db, create_test_user, create_test_product, get_auth_headers
    ):
        user = create_test_user()
        product = create_test_product()
        _create_stock(db, product.id)

        headers = get_auth_headers(user.email, "TestPassword123!")
        response = client.get("/api/v1/mobile/quick-summary", headers=headers)

        assert response.status_code == 200
        body = response.json()
        assert body["low_stock_alerts"] >= 1
        assert "revenue_today" in body
        assert "orders_today" in body

    def test_alerts_returns_low_stock_entry(
        self, client, db, create_test_user, create_test_product, get_auth_headers
    ):
        user = create_test_user()
        product = create_test_product()
        _create_stock(db, product.id)

        headers = get_auth_headers(user.email, "TestPassword123!")
        response = client.get("/api/v1/mobile/alerts?limit=10", headers=headers)

        assert response.status_code == 200
        alerts = response.json()
        assert any(alert["type"] == "low_stock" for alert in alerts)

    def test_forecasts_endpoint_returns_list(
        self, client, create_test_user, get_auth_headers
    ):
        user = create_test_user()
        headers = get_auth_headers(user.email, "TestPassword123!")

        response = client.get("/api/v1/mobile/forecasts?limit=5", headers=headers)

        assert response.status_code == 200
        assert isinstance(response.json(), list)
