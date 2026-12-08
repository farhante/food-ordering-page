import pytest

from app import validate_order


def valid_payload():
    return {
        "customer_name": "Test Customer",
        "phone": "+923001234567",
        "delivery_address": "House 10, Example Road, Lahore",
        "notes": "Call on arrival",
        "items": [{"product_id": 1, "quantity": 2}],
    }


def test_valid_order_is_normalized():
    cleaned, problem = validate_order(valid_payload())
    assert problem is None
    assert cleaned["customer_name"] == "Test Customer"
    assert cleaned["items"] == [{"product_id": 1, "quantity": 2}]


@pytest.mark.parametrize("field,value", [
    ("customer_name", "A"),
    ("customer_name", "x" * 101),
    ("phone", "not-a-phone"),
    ("delivery_address", "No"),
    ("notes", "x" * 501),
    ("items", []),
    ("items", [{"product_id": 1, "quantity": 0}]),
    ("items", [{"product_id": True, "quantity": 1}]),
    ("items", [{"product_id": 1, "quantity": 21}]),
])
def test_invalid_order_is_rejected(field, value):
    payload = valid_payload()
    payload[field] = value
    cleaned, problem = validate_order(payload)
    assert cleaned is None
    assert problem


def test_client_cannot_add_price_field_to_order_item():
    payload = valid_payload()
    payload["items"][0]["price"] = 0.01
    cleaned, problem = validate_order(payload)
    assert problem is None
    assert "price" not in cleaned["items"][0]


def test_non_object_payload_is_rejected():
    cleaned, problem = validate_order(["not", "an", "object"])
    assert cleaned is None
    assert problem
