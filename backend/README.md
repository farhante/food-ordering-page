# Flask API

The API is the application layer between the customer-facing frontend and MariaDB. The browser must never connect directly to the database.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | API and database health |
| GET | /api/categories | List available menu categories |
| GET | /api/products | List available products |
| GET | /api/products?category=Shawarma | Filter products by category |
| GET | /api/products/{id} | Retrieve one available product |
| POST | /api/orders | Create an order |
| GET | /api/orders/{id}?phone={phone} | Retrieve an order using its checkout phone number |

## Create an order

Example request:

```json
{
  "customer_name": "Test Customer",
  "phone": "+923001234567",
  "delivery_address": "House 10, Example Road, Lahore",
  "notes": "Please call on arrival",
  "items": [
    { "product_id": 1, "quantity": 2 },
    { "product_id": 5, "quantity": 1 }
  ]
}
```

The API reads product prices from MariaDB and calculates the total on the server. Any price supplied by a browser is ignored. The order and its line items are written in one database transaction.

## Local setup

1. Create the database and tables by running `database/init/01_schema.sql` against MariaDB.
2. Copy `.env.example` to `.env` and set the database connection values.
3. Install dependencies: `python -m pip install -r requirements.txt`.
4. Start the API: `python app.py`.

The API listens on port 5000 by default.

## Current scope

This is a learning application. Customer ordering and database-backed menu endpoints are implemented first. Customer accounts, admin product management, payment processing, authentication, rate limiting, migrations, and production deployment are separate future tasks and must be designed and security-tested before real-world use.
