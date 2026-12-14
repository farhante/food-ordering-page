import pytest

from app import app


@pytest.fixture()
def client():
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


def test_health_confirms_database_connection(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "database": "connected",
    }


def test_products_endpoint_reads_seeded_database(client):
    response = client.get("/api/products")
    body = response.get_json()

    assert response.status_code == 200
    assert body["count"] >= 15
    assert len(body["products"]) == body["count"]
    assert body["products"][0]["name"] == "Classic Chicken Shawarma"
    assert body["products"][0]["price"] == 480.0


def test_category_filter_reads_database(client):
    response = client.get("/api/products?category=Shawarma")
    body = response.get_json()

    assert response.status_code == 200
    assert body["count"] == 4
    assert all(product["category"] == "Shawarma" for product in body["products"])


def test_categories_endpoint_reads_database(client):
    response = client.get("/api/categories")
    body = response.get_json()

    assert response.status_code == 200
    assert "Shawarma" in body["categories"]
    assert "Burgers" in body["categories"]


def test_single_product_endpoint(client):
    response = client.get("/api/products/1")
    body = response.get_json()

    assert response.status_code == 200
    assert body["product"]["id"] == 1
    assert body["product"]["name"] == "Classic Chicken Shawarma"


def test_missing_product_returns_404(client):
    response = client.get("/api/products/999999")
    assert response.status_code == 404


def test_order_is_saved_and_total_comes_from_database_price(client):
    payload = {
        "customer_name": "Integration Test",
        "phone": "+923001234567",
        "delivery_address": "Test address, Lahore",
        "notes": "Automated integration test",
        "items": [
            {"product_id": 1, "quantity": 2, "price": 0.01}
        ],
    }

    create_response = client.post("/api/orders", json=payload)
    created = create_response.get_json()

    assert create_response.status_code == 201
    assert created["order"]["status"] == "pending"
    assert created["order"]["item_count"] == 2
    assert created["order"]["subtotal"] == 960.0
    assert created["order"]["total"] == 960.0

    order_id = created["order"]["id"]
    lookup_response = client.get(
        f"/api/orders/{order_id}?phone=%2B923001234567"
    )
    order_body = lookup_response.get_json()["order"]

    assert lookup_response.status_code == 200
    assert order_body["id"] == order_id
    assert order_body["customer_name"] == "Integration Test"
    assert order_body["total"] == 960.0
    assert len(order_body["items"]) == 1
    assert order_body["items"][0]["quantity"] == 2
    assert order_body["items"][0]["unit_price"] == 480.0


def test_order_cannot_be_retrieved_with_wrong_phone(client):
    payload = {
        "customer_name": "Privacy Test",
        "phone": "+923009876543",
        "delivery_address": "Test address, Lahore",
        "items": [{"product_id": 1, "quantity": 1}],
    }
    create_response = client.post("/api/orders", json=payload)
    order_id = create_response.get_json()["order"]["id"]

    response = client.get(f"/api/orders/{order_id}?phone=%2B923000000000")
    assert response.status_code == 404


def test_order_rejects_unavailable_product(client):
    payload = {
        "customer_name": "Invalid Product",
        "phone": "+923001112233",
        "delivery_address": "Test address, Lahore",
        "items": [{"product_id": 999999, "quantity": 1}],
    }
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 400

def test_customer_can_register_login_and_use_jwt(client):
    import uuid

    unique = uuid.uuid4().hex[:12]
    payload = {
        "name": "JWT Integration Customer",
        "email": f"jwt-{unique}@example.test",
        "phone": f"+9230{int(unique[:7], 16) % 10_000_000:07d}",
        "password": "Correct-Horse-Battery-42!",
    }

    register_response = client.post("/api/auth/register", json=payload)
    registered = register_response.get_json()

    assert register_response.status_code == 201
    assert registered["user"]["role"] == "customer"
    assert registered["token_type"] == "Bearer"
    assert registered["access_token"]

    login_response = client.post(
        "/api/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    logged_in = login_response.get_json()

    assert login_response.status_code == 200
    assert logged_in["token_type"] == "Bearer"
    assert logged_in["access_token"]

    me_response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {logged_in['access_token']}"},
    )
    me = me_response.get_json()

    assert me_response.status_code == 200
    assert me["user"]["email"] == payload["email"]
    assert me["user"]["role"] == "customer"


def test_customer_login_rejects_wrong_password(client):
    import uuid

    unique = uuid.uuid4().hex[:12]
    payload = {
        "name": "JWT Invalid Password",
        "email": f"bad-login-{unique}@example.test",
        "phone": f"+9231{int(unique[:7], 16) % 10_000_000:07d}",
        "password": "Correct-Horse-Battery-42!",
    }
    register_response = client.post("/api/auth/register", json=payload)
    assert register_response.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={"email": payload["email"], "password": "Wrong-Password-123!"},
    )
    assert response.status_code == 401


def test_customer_profile_rejects_missing_and_invalid_jwt(client):
    missing = client.get("/api/auth/me")
    invalid = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401

