import os
import re
from decimal import Decimal

import pymysql
from flask import Flask, jsonify, request
from pymysql.cursors import DictCursor
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


def get_db_connection():
    """Create a short-lived database connection for one request."""
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "shawarma_app"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "shawarma_house"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        connect_timeout=int(os.getenv("DB_CONNECT_TIMEOUT", "5")),
        autocommit=False,
    )


def error(message, status):
    return jsonify({"error": message}), status


@app.get("/api/health")
def health():
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 AS database_ok")
            cursor.fetchone()
        connection.close()
        return jsonify({"status": "ok", "database": "connected"}), 200
    except pymysql.MySQLError:
        app.logger.exception("Database health check failed")
        return error("Service temporarily unavailable", 503)


@app.get("/api/categories")
def list_categories():
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT DISTINCT category
                   FROM products
                   WHERE is_available = 1
                   ORDER BY category"""
            )
            categories = [row["category"] for row in cursor.fetchall()]
        return jsonify({"categories": categories})
    except pymysql.MySQLError:
        app.logger.exception("Could not retrieve categories")
        return error("Could not retrieve categories", 503)
    finally:
        if connection:
            connection.close()


@app.get("/api/products")
def list_products():
    category = request.args.get("category", "").strip()
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            if category and category.lower() != "all":
                cursor.execute(
                    """SELECT id, category, name, description, price, image_url, tag
                       FROM products
                       WHERE is_available = 1 AND category = %s
                       ORDER BY display_order, id""",
                    (category,),
                )
            else:
                cursor.execute(
                    """SELECT id, category, name, description, price, image_url, tag
                       FROM products
                       WHERE is_available = 1
                       ORDER BY display_order, id"""
                )
            rows = cursor.fetchall()
        for row in rows:
            row["price"] = float(row["price"])
        return jsonify({"products": rows, "count": len(rows)})
    except pymysql.MySQLError:
        app.logger.exception("Could not retrieve products")
        return error("Could not retrieve products", 503)
    finally:
        if connection:
            connection.close()


@app.get("/api/products/<int:product_id>")
def get_product(product_id):
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id, category, name, description, price, image_url, tag
                   FROM products
                   WHERE id = %s AND is_available = 1""",
                (product_id,),
            )
            product = cursor.fetchone()
        if not product:
            return error("Product not found", 404)
        product["price"] = float(product["price"])
        return jsonify({"product": product})
    except pymysql.MySQLError:
        app.logger.exception("Could not retrieve product")
        return error("Could not retrieve product", 503)
    finally:
        if connection:
            connection.close()


def validate_order(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    name = payload.get("customer_name")
    phone = payload.get("phone")
    address = payload.get("delivery_address")
    items = payload.get("items")
    notes = payload.get("notes", "")

    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 100:
        return None, "customer_name must be between 2 and 100 characters"
    if not isinstance(phone, str) or not re.fullmatch(r"[0-9+()\\-\\s]{7,20}", phone.strip()):
        return None, "phone must contain 7 to 20 valid phone characters"
    if not isinstance(address, str) or not 5 <= len(address.strip()) <= 500:
        return None, "delivery_address must be between 5 and 500 characters"
    if not isinstance(items, list) or not 1 <= len(items) <= 20:
        return None, "items must contain between 1 and 20 products"
    if not isinstance(notes, str) or len(notes) > 500:
        return None, "notes must be 500 characters or fewer"

    clean_items = []
    for item in items:
        if not isinstance(item, dict):
            return None, "Each item must be an object"
        product_id = item.get("product_id")
        quantity = item.get("quantity")
        if type(product_id) is not int or product_id <= 0:
            return None, "Each product_id must be a positive integer"
        if type(quantity) is not int or not 1 <= quantity <= 20:
            return None, "Each quantity must be an integer from 1 to 20"
        clean_items.append({"product_id": product_id, "quantity": quantity})

    return {
        "customer_name": name.strip(),
        "phone": phone.strip(),
        "delivery_address": address.strip(),
        "notes": notes.strip(),
        "items": clean_items,
    }, None


@app.post("/api/orders")
def create_order():
    payload, validation_error = validate_order(request.get_json(silent=True))
    if validation_error:
        return error(validation_error, 400)

    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            product_ids = sorted({item["product_id"] for item in payload["items"]})
            placeholders = ",".join(["%s"] * len(product_ids))
            cursor.execute(
                f"""SELECT id, name, price
                    FROM products
                    WHERE is_available = 1 AND id IN ({placeholders})
                    FOR UPDATE""",
                product_ids,
            )
            products_by_id = {row["id"]: row for row in cursor.fetchall()}

            if len(products_by_id) != len(product_ids):
                connection.rollback()
                return error("One or more products are unavailable", 400)

            # Prices are always read from MariaDB; client-submitted prices are ignored.
            total = Decimal("0.00")
            order_lines = []
            for item in payload["items"]:
                product = products_by_id[item["product_id"]]
                unit_price = Decimal(str(product["price"]))
                line_total = unit_price * item["quantity"]
                total += line_total
                order_lines.append((product["id"], product["name"], item["quantity"], unit_price, line_total))

            cursor.execute(
                """INSERT INTO orders
                   (customer_name, phone, delivery_address, notes, status, subtotal, total)
                   VALUES (%s, %s, %s, %s, 'pending', %s, %s)""",
                (
                    payload["customer_name"],
                    payload["phone"],
                    payload["delivery_address"],
                    payload["notes"] or None,
                    total,
                    total,
                ),
            )
            order_id = cursor.lastrowid

            cursor.executemany(
                """INSERT INTO order_items
                   (order_id, product_id, product_name, quantity, unit_price, line_total)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [
                    (order_id, product_id, product_name, quantity, unit_price, line_total)
                    for product_id, product_name, quantity, unit_price, line_total in order_lines
                ],
            )

        connection.commit()
        return jsonify({
            "message": "Order created",
            "order": {
                "id": order_id,
                "status": "pending",
                "item_count": sum(item["quantity"] for item in payload["items"]),
                "subtotal": float(total),
                "total": float(total),
            },
        }), 201
    except pymysql.MySQLError:
        if connection:
            connection.rollback()
        app.logger.exception("Order creation failed")
        return error("Could not create order", 503)
    finally:
        if connection:
            connection.close()


@app.get("/api/orders/<int:order_id>")
def get_order(order_id):
    """Order lookup requires the phone number supplied at checkout."""
    phone = request.args.get("phone", "").strip()
    if not phone or len(phone) > 20:
        return error("A valid phone query parameter is required", 400)

    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id, customer_name, phone, delivery_address, notes,
                          status, subtotal, total, created_at
                   FROM orders
                   WHERE id = %s AND phone = %s""",
                (order_id, phone),
            )
            order = cursor.fetchone()
            if not order:
                return error("Order not found", 404)

            cursor.execute(
                """SELECT product_id, product_name, quantity, unit_price, line_total
                   FROM order_items WHERE order_id = %s ORDER BY id""",
                (order_id,),
            )
            order["items"] = cursor.fetchall()

        for key in ("subtotal", "total"):
            order[key] = float(order[key])
        for item in order["items"]:
            item["unit_price"] = float(item["unit_price"])
            item["line_total"] = float(item["line_total"])
        order["created_at"] = order["created_at"].isoformat()
        return jsonify({"order": order})
    except pymysql.MySQLError:
        app.logger.exception("Order lookup failed")
        return error("Could not retrieve order", 503)
    finally:
        if connection:
            connection.close()


@app.errorhandler(404)
def not_found(_exception):
    return error("Endpoint not found", 404)


@app.errorhandler(405)
def method_not_allowed(_exception):
    return error("Method not allowed", 405)


@app.errorhandler(413)
def request_too_large(_exception):
    return error("Request body is too large", 413)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
