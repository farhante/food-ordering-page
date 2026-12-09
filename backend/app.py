import os
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from functools import wraps

import jwt
import pymysql
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from pymysql.cursors import DictCursor

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
password_hasher = PasswordHasher()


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


def token_secret():
    secret = os.getenv("JWT_SECRET")
    if not secret or len(secret) < 32:
        raise RuntimeError("JWT_SECRET must be configured with at least 32 characters")
    return secret


def create_access_token(user):
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=int(os.getenv("JWT_ACCESS_MINUTES", "30")))
    return jwt.encode(
        {
            "sub": str(user["id"]),
            "email": user["email"],
            "role": user["role"],
            "iat": now,
            "exp": expires,
            "iss": os.getenv("JWT_ISSUER", "shawarma-house-api"),
            "aud": os.getenv("JWT_AUDIENCE", "shawarma-house"),
        },
        token_secret(),
        algorithm="HS256",
    )


def require_auth(*allowed_roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            scheme, _, token = header.partition(" ")
            if scheme.lower() != "bearer" or not token:
                return error("Bearer access token required", 401)
            try:
                claims = jwt.decode(
                    token,
                    token_secret(),
                    algorithms=["HS256"],
                    issuer=os.getenv("JWT_ISSUER", "shawarma-house-api"),
                    audience=os.getenv("JWT_AUDIENCE", "shawarma-house"),
                    options={"require": ["sub", "iat", "exp", "iss", "aud"]},
                )
                user_id = int(claims["sub"])
            except (jwt.InvalidTokenError, ValueError, RuntimeError):
                return error("Invalid or expired access token", 401)

            connection = None
            try:
                connection = get_db_connection()
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT id, name, email, phone, role, is_active FROM users WHERE id = %s",
                        (user_id,),
                    )
                    user = cursor.fetchone()
                if not user or not user["is_active"]:
                    return error("Account is unavailable", 401)
                if allowed_roles and user["role"] not in allowed_roles:
                    return error("Insufficient permissions", 403)
                g.current_user = user
            except pymysql.MySQLError:
                app.logger.exception("Authentication database lookup failed")
                return error("Authentication service temporarily unavailable", 503)
            finally:
                if connection:
                    connection.close()
            return view(*args, **kwargs)
        return wrapped
    return decorator


def validate_registration(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"
    name = payload.get("name")
    email = payload.get("email")
    phone = payload.get("phone")
    password = payload.get("password")
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 100:
        return None, "name must be between 2 and 100 characters"
    if not isinstance(email, str) or len(email.strip()) > 254 or not re.fullmatch(
        r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()
    ):
        return None, "A valid email address is required"
    if not isinstance(phone, str) or not re.fullmatch(r"[0-9+()\s-]{7,20}", phone.strip()):
        return None, "phone must contain 7 to 20 valid phone characters"
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        return None, "password must be between 12 and 128 characters"
    return {
        "name": name.strip(),
        "email": email.strip().lower(),
        "phone": phone.strip(),
        "password": password,
    }, None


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


@app.post("/api/auth/register")
def register():
    payload, problem = validate_registration(request.get_json(silent=True))
    if problem:
        return error(problem, 400)
    connection = None
    try:
        password_hash = password_hasher.hash(payload["password"])
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO users (name, email, phone, password_hash, role)
                   VALUES (%s, %s, %s, %s, 'customer')""",
                (payload["name"], payload["email"], payload["phone"], password_hash),
            )
            user_id = cursor.lastrowid
        connection.commit()
        user = {
            "id": user_id, "name": payload["name"], "email": payload["email"],
            "phone": payload["phone"], "role": "customer",
        }
        return jsonify({
            "message": "Customer account created",
            "user": user,
            "access_token": create_access_token(user),
            "token_type": "Bearer",
            "expires_in": int(os.getenv("JWT_ACCESS_MINUTES", "30")) * 60,
        }), 201
    except pymysql.err.IntegrityError:
        if connection:
            connection.rollback()
        return error("An account with this email or phone already exists", 409)
    except (pymysql.MySQLError, RuntimeError):
        if connection:
            connection.rollback()
        app.logger.exception("Customer registration failed")
        return error("Could not create account", 503)
    finally:
        if connection:
            connection.close()


@app.post("/api/auth/login")
def login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error("Request body must be a JSON object", 400)
    email = payload.get("email")
    password = payload.get("password")
    if not isinstance(email, str) or not isinstance(password, str) or len(password) > 128:
        return error("Valid email and password are required", 400)

    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id, name, email, phone, password_hash, role, is_active
                   FROM users WHERE email = %s""",
                (email.strip().lower(),),
            )
            user = cursor.fetchone()
        if not user or not user["is_active"]:
            return error("Invalid email or password", 401)
        try:
            password_hasher.verify(user["password_hash"], password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return error("Invalid email or password", 401)
        if password_hasher.check_needs_rehash(user["password_hash"]):
            new_hash = password_hasher.hash(password)
            with connection.cursor() as cursor:
                cursor.execute("UPDATE users SET password_hash = %s WHERE id = %s", (new_hash, user["id"]))
            connection.commit()
        public_user = {key: user[key] for key in ("id", "name", "email", "phone", "role")}
        return jsonify({
            "message": "Login successful",
            "user": public_user,
            "access_token": create_access_token(public_user),
            "token_type": "Bearer",
            "expires_in": int(os.getenv("JWT_ACCESS_MINUTES", "30")) * 60,
        })
    except (pymysql.MySQLError, RuntimeError):
        app.logger.exception("Login failed")
        return error("Authentication service temporarily unavailable", 503)
    finally:
        if connection:
            connection.close()


@app.get("/api/auth/me")
@require_auth("customer", "admin")
def current_user():
    return jsonify({"user": {
        "id": g.current_user["id"],
        "name": g.current_user["name"],
        "email": g.current_user["email"],
        "phone": g.current_user["phone"],
        "role": g.current_user["role"],
    }})


@app.get("/api/categories")
def list_categories():
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT DISTINCT category FROM products WHERE is_available = 1 ORDER BY category"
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
                       FROM products WHERE is_available = 1 AND category = %s
                       ORDER BY display_order, id""", (category,)
                )
            else:
                cursor.execute(
                    """SELECT id, category, name, description, price, image_url, tag
                       FROM products WHERE is_available = 1 ORDER BY display_order, id"""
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
                   FROM products WHERE id = %s AND is_available = 1""", (product_id,)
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
    name, phone, address = payload.get("customer_name"), payload.get("phone"), payload.get("delivery_address")
    items, notes = payload.get("items"), payload.get("notes", "")
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 100:
        return None, "customer_name must be between 2 and 100 characters"
    if not isinstance(phone, str) or not re.fullmatch(r"[0-9+()\s-]{7,20}", phone.strip()):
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
        product_id, quantity = item.get("product_id"), item.get("quantity")
        if type(product_id) is not int or product_id <= 0:
            return None, "Each product_id must be a positive integer"
        if type(quantity) is not int or not 1 <= quantity <= 20:
            return None, "Each quantity must be an integer from 1 to 20"
        clean_items.append({"product_id": product_id, "quantity": quantity})
    return {
        "customer_name": name.strip(), "phone": phone.strip(),
        "delivery_address": address.strip(), "notes": notes.strip(), "items": clean_items,
    }, None


@app.post("/api/orders")
def create_order():
    payload, problem = validate_order(request.get_json(silent=True))
    if problem:
        return error(problem, 400)
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            product_ids = sorted({item["product_id"] for item in payload["items"]})
            placeholders = ",".join(["%s"] * len(product_ids))
            cursor.execute(
                f"""SELECT id, name, price FROM products
                    WHERE is_available = 1 AND id IN ({placeholders}) FOR UPDATE""", product_ids
            )
            products = {row["id"]: row for row in cursor.fetchall()}
            if len(products) != len(product_ids):
                connection.rollback()
                return error("One or more products are unavailable", 400)
            total, lines = Decimal("0.00"), []
            for item in payload["items"]:
                product = products[item["product_id"]]
                price = Decimal(str(product["price"]))
                line_total = price * item["quantity"]
                total += line_total
                lines.append((product["id"], product["name"], item["quantity"], price, line_total))
            cursor.execute(
                """INSERT INTO orders
                   (user_id, customer_name, phone, delivery_address, notes, status, subtotal, total)
                   VALUES (%s, %s, %s, %s, %s, 'pending', %s, %s)""",
                (None, payload["customer_name"], payload["phone"], payload["delivery_address"],
                 payload["notes"] or None, total, total),
            )
            order_id = cursor.lastrowid
            cursor.executemany(
                """INSERT INTO order_items
                   (order_id, product_id, product_name, quantity, unit_price, line_total)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [(order_id, *line) for line in lines],
            )
        connection.commit()
        return jsonify({"message": "Order created", "order": {
            "id": order_id, "status": "pending",
            "item_count": sum(item["quantity"] for item in payload["items"]),
            "subtotal": float(total), "total": float(total),
        }}), 201
    except pymysql.MySQLError:
        if connection:
            connection.rollback()
        app.logger.exception("Order creation failed")
        return error("Could not create order", 503)
    finally:
        if connection:
            connection.close()


@app.post("/api/account/orders")
@require_auth("customer")
def create_account_order():
    payload, problem = validate_order(request.get_json(silent=True))
    if problem:
        return error(problem, 400)
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            ids = sorted({item["product_id"] for item in payload["items"]})
            marks = ",".join(["%s"] * len(ids))
            cursor.execute(
                f"SELECT id, name, price FROM products WHERE is_available=1 AND id IN ({marks}) FOR UPDATE", ids
            )
            products = {row["id"]: row for row in cursor.fetchall()}
            if len(products) != len(ids):
                connection.rollback()
                return error("One or more products are unavailable", 400)
            total, lines = Decimal("0.00"), []
            for item in payload["items"]:
                product = products[item["product_id"]]
                price = Decimal(str(product["price"]))
                line_total = price * item["quantity"]
                total += line_total
                lines.append((product["id"], product["name"], item["quantity"], price, line_total))
            cursor.execute(
                """INSERT INTO orders
                   (user_id, customer_name, phone, delivery_address, notes, status, subtotal, total)
                   VALUES (%s, %s, %s, %s, %s, 'pending', %s, %s)""",
                (g.current_user["id"], payload["customer_name"], payload["phone"],
                 payload["delivery_address"], payload["notes"] or None, total, total),
            )
            order_id = cursor.lastrowid
            cursor.executemany(
                """INSERT INTO order_items
                   (order_id, product_id, product_name, quantity, unit_price, line_total)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [(order_id, *line) for line in lines],
            )
        connection.commit()
        return jsonify({"message": "Order created", "order": {
            "id": order_id, "status": "pending",
            "item_count": sum(item["quantity"] for item in payload["items"]),
            "subtotal": float(total), "total": float(total),
        }}), 201
    except pymysql.MySQLError:
        if connection:
            connection.rollback()
        app.logger.exception("Account order creation failed")
        return error("Could not create order", 503)
    finally:
        if connection:
            connection.close()


@app.get("/api/account/orders")
@require_auth("customer")
def list_my_orders():
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id, status, subtotal, total, created_at FROM orders
                   WHERE user_id = %s ORDER BY created_at DESC LIMIT 100""",
                (g.current_user["id"],),
            )
            orders = cursor.fetchall()
        for order in orders:
            order["subtotal"] = float(order["subtotal"])
            order["total"] = float(order["total"])
            order["created_at"] = order["created_at"].isoformat()
        return jsonify({"orders": orders})
    except pymysql.MySQLError:
        app.logger.exception("Customer order list failed")
        return error("Could not retrieve orders", 503)
    finally:
        if connection:
            connection.close()


@app.get("/api/account/orders/<int:order_id>")
@require_auth("customer")
def get_my_order(order_id):
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id, customer_name, phone, delivery_address, notes, status,
                          subtotal, total, created_at FROM orders
                   WHERE id = %s AND user_id = %s""",
                (order_id, g.current_user["id"]),
            )
            order = cursor.fetchone()
            if not order:
                return error("Order not found", 404)
            cursor.execute(
                """SELECT product_id, product_name, quantity, unit_price, line_total
                   FROM order_items WHERE order_id = %s ORDER BY id""", (order_id,)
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
        app.logger.exception("Customer order lookup failed")
        return error("Could not retrieve order", 503)
    finally:
        if connection:
            connection.close()


@app.get("/api/admin/orders")
@require_auth("admin")
def admin_list_orders():
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id, user_id, customer_name, phone, delivery_address, status,
                          subtotal, total, created_at FROM orders
                   ORDER BY created_at DESC LIMIT 200"""
            )
            rows = cursor.fetchall()
        for row in rows:
            row["subtotal"], row["total"] = float(row["subtotal"]), float(row["total"])
            row["created_at"] = row["created_at"].isoformat()
        return jsonify({"orders": rows})
    except pymysql.MySQLError:
        app.logger.exception("Admin order listing failed")
        return error("Could not retrieve orders", 503)
    finally:
        if connection:
            connection.close()


@app.patch("/api/admin/orders/<int:order_id>/status")
@require_auth("admin")
def admin_update_order_status(order_id):
    payload = request.get_json(silent=True)
    allowed = {"pending", "confirmed", "preparing", "out_for_delivery", "completed", "cancelled"}
    status = payload.get("status") if isinstance(payload, dict) else None
    if status not in allowed:
        return error("A valid order status is required", 400)
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("UPDATE orders SET status = %s WHERE id = %s", (status, order_id))
            if cursor.rowcount == 0:
                cursor.execute("SELECT id FROM orders WHERE id = %s", (order_id,))
                if not cursor.fetchone():
                    return error("Order not found", 404)
        connection.commit()
        return jsonify({"message": "Order status updated", "order_id": order_id, "status": status})
    except pymysql.MySQLError:
        if connection:
            connection.rollback()
        app.logger.exception("Admin order status update failed")
        return error("Could not update order", 503)
    finally:
        if connection:
            connection.close()


@app.post("/api/admin/products")
@require_auth("admin")
def admin_create_product():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error("Request body must be a JSON object", 400)
    category, name = payload.get("category"), payload.get("name")
    description, price = payload.get("description"), payload.get("price")
    if not isinstance(category, str) or not 1 <= len(category.strip()) <= 60:
        return error("Valid category is required", 400)
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 120:
        return error("Product name must be 2 to 120 characters", 400)
    if not isinstance(description, str) or len(description) > 500:
        return error("Description must be 500 characters or fewer", 400)
    try:
        price = Decimal(str(price))
        if not price.is_finite() or price < 0 or price > Decimal("99999999.99"):
            raise InvalidOperation
    except Exception:
        return error("A valid non-negative price is required", 400)
    image_url, tag = payload.get("image_url"), payload.get("tag")
    if image_url is not None and (not isinstance(image_url, str) or len(image_url) > 1000):
        return error("image_url must be 1000 characters or fewer", 400)
    if tag is not None and (not isinstance(tag, str) or len(tag) > 40):
        return error("tag must be 40 characters or fewer", 400)
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO products (category, name, description, price, image_url, tag)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (category.strip(), name.strip(), description.strip(), price, image_url, tag),
            )
            product_id = cursor.lastrowid
        connection.commit()
        return jsonify({"message": "Product created", "product_id": product_id}), 201
    except pymysql.err.IntegrityError:
        if connection:
            connection.rollback()
        return error("A product with this name already exists", 409)
    except pymysql.MySQLError:
        if connection:
            connection.rollback()
        app.logger.exception("Admin product creation failed")
        return error("Could not create product", 503)
    finally:
        if connection:
            connection.close()


@app.patch("/api/admin/products/<int:product_id>/availability")
@require_auth("admin")
def admin_update_product_availability(product_id):
    payload = request.get_json(silent=True)
    available = payload.get("is_available") if isinstance(payload, dict) else None
    if type(available) is not bool:
        return error("is_available must be true or false", 400)
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("UPDATE products SET is_available = %s WHERE id = %s", (available, product_id))
            if cursor.rowcount == 0:
                cursor.execute("SELECT id FROM products WHERE id = %s", (product_id,))
                if not cursor.fetchone():
                    return error("Product not found", 404)
        connection.commit()
        return jsonify({"message": "Product availability updated", "product_id": product_id,
                        "is_available": available})
    except pymysql.MySQLError:
        if connection:
            connection.rollback()
        app.logger.exception("Admin product availability update failed")
        return error("Could not update product", 503)
    finally:
        if connection:
            connection.close()


@app.get("/api/orders/<int:order_id>")
def get_guest_order(order_id):
    """Legacy guest order lookup; account orders use ownership-checked endpoints."""
    phone = request.args.get("phone", "").strip()
    if not phone or len(phone) > 20:
        return error("A valid phone query parameter is required", 400)
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id, customer_name, phone, delivery_address, notes, status,
                          subtotal, total, created_at FROM orders
                   WHERE id = %s AND user_id IS NULL AND phone = %s""", (order_id, phone)
            )
            order = cursor.fetchone()
            if not order:
                return error("Order not found", 404)
            cursor.execute(
                """SELECT product_id, product_name, quantity, unit_price, line_total
                   FROM order_items WHERE order_id = %s ORDER BY id""", (order_id,)
            )
            order["items"] = cursor.fetchall()
        for key in ("subtotal", "total"):
            order[key] = float(order[key])
        for item in order["items"]:
            item["unit_price"], item["line_total"] = float(item["unit_price"]), float(item["line_total"])
        order["created_at"] = order["created_at"].isoformat()
        return jsonify({"order": order})
    except pymysql.MySQLError:
        app.logger.exception("Guest order lookup failed")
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
