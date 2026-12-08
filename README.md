# Shawarma House — DevSecOps & Security Lab

A deliberately small food-ordering application used as a practical target for learning and demonstrating application, database, container, and CI/CD security.

**The primary objective is security engineering, not building a feature-rich restaurant platform.**

## Architecture

```text
Customer browser
      |
      v
Nginx (frontend container)
      |
      | /api requests
      v
Flask REST API (backend container)
      |
      v
MariaDB (database container)
```

The development and security-testing environment is Kali Linux running in a VirtualBox VM. Application services will run in separate Docker containers. Ubuntu-based images can be used for the frontend and backend containers; Kali remains the VM host.

## Current application components

- **Frontend:** React + Vite. Existing visual design is being kept unchanged while backend functionality is developed.
- **Frontend web server:** Nginx will serve the production frontend and reverse-proxy API requests.
- **Backend:** Python Flask REST API.
- **Database:** MariaDB with products, orders, and order-items tables.
- **API capabilities:** product/category retrieval, order creation, and order lookup.
- **Order integrity:** the backend calculates order totals from database prices; it does not trust prices submitted by the browser.

## Security learning objectives

- **Linux and container security:** least privilege, non-root execution, Linux capabilities, read-only filesystems, resource limits, network isolation, and secrets handling.
- **Host and container controls:** AppArmor / SELinux and seccomp.
- **Container assessment:** Docker Bench for Security and Trivy.
- **Web and API security:** OWASP Top 10 and OWASP API Security Top 10, authentication, authorisation, input validation, and security logging.
- **Reverse-proxy security:** Nginx configuration, TLS, security headers, and request restrictions.
- **CI/CD pipeline security:** automated code and dependency checks, secret detection, container image scanning, and dynamic application security testing.

## Repository layout

```text
backend/
  app.py
  requirements.txt
  requirements-dev.txt
  .env.example
  tests/
database/
  init/
    01_schema.sql
frontend/
  src/
```

## Delivery sequence

1. Complete the basic application logic and database integration.
2. Connect the existing frontend to the API without redesigning the pages.
3. Run the application and test the complete ordering flow.
4. Containerise Nginx, Flask, and MariaDB using Docker Compose.
5. Apply and validate container hardening controls.
6. Assess images and Docker configuration with Trivy and Docker Bench for Security.
7. Test web and API security using controlled, authorised lab exercises and tools such as OWASP ZAP.
8. Add security checks to GitHub Actions and document findings, remediation, and retesting.

## Development principles

- The browser must never connect directly to MariaDB.
- SQL queries use parameter binding for user-supplied values.
- Order totals are calculated server-side using database prices.
- Database writes for an order and its line items use a transaction.
- Never commit passwords, tokens, private keys, or real environment files.
- Scanner results are evidence for assessment, not proof that an application is secure.
- Test only systems and environments for which permission has been granted.

## Current status

The initial Flask API, MariaDB schema/seed data, and API input-validation tests have been added. Frontend redesign is intentionally deferred. Authentication, admin product management, payment processing, production deployment, and additional security controls remain future work.
