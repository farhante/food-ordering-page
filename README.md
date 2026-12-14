# Shawarma House — DevSecOps & Security Lab

A deliberately small food-ordering application used to implement and assess application, API, database, container, and CI/CD security controls.

**The primary objective is security engineering. The existing customer-facing design is retained; the focus is on secure implementation rather than adding unnecessary features.**

## Architecture

```text
Customer browser
      |
      | HTTP in local lab / HTTPS after TLS deployment
      v
Nginx frontend container
      |  serves React production build
      |  proxies /api/*
      v
Flask REST API container (Gunicorn)
      |
      v
MariaDB container
```

The database is attached only to an internal Docker network. The API is not published on the host in the Compose configuration. Only the Nginx frontend port is published.

## Technology

- Frontend: React 19 + Vite
- Reverse proxy and static web server: Nginx unprivileged image
- Backend: Python Flask + Gunicorn
- Database: MariaDB 11.4
- Authentication: JWT access tokens and Argon2id password hashing
- Tests: pytest and MariaDB integration tests
- Security assessment: Trivy, Docker Bench for Security, OWASP ZAP

## Implemented application capabilities

- Public menu category and product retrieval.
- Guest order creation and guest order lookup.
- Customer registration and login.
- JWT-protected customer profile and account order endpoints.
- Admin-only order listing/status updates and product creation/availability updates.
- Server-side order total calculation from database prices.
- Database transactions for order and line-item writes.
- Request body size limit and input validation.

## Docker implementation

The repository includes:
- `backend/Dockerfile`: Python API image, Gunicorn runtime, non-root application user.
- `frontend/Dockerfile`: multi-stage frontend build and unprivileged Nginx runtime.
- `frontend/nginx/default.conf`: static frontend, API reverse proxy, basic security headers.
- `docker-compose.yml`: database, backend and frontend services, health checks, separate networks, persistent database volume, and initial container hardening.
- `.env.example`: configuration template.

### Start the local Docker lab

1. Install Docker Engine and the Docker Compose plugin on the Linux host.
2. Copy `.env.example` to `.env`.
3. Replace every placeholder with unique strong random values. Do not commit `.env`.
4. Build and start the services:

```bash
docker compose config
docker compose build
docker compose up -d
docker compose ps
```

5. Open `http://localhost:8080` by default.
6. Check the frontend health endpoint and API health through Nginx:

```bash
curl -i http://localhost:8080/health
curl -i http://localhost:8080/api/health
```

The first MariaDB startup initializes the schema and seed menu from `database/init`. Initialization scripts run only when the database data directory is first created. Existing persistent volumes are not automatically reinitialized when SQL files change.

For local learning, the published Nginx port uses HTTP. Configure and validate TLS before exposing the service to the internet. Do not use the example credentials in any deployed environment.

## Security objectives

- Least privilege and non-root container execution.
- Drop Linux capabilities and prevent privilege escalation.
- Read-only container filesystems and limited writable temporary paths.
- Separate frontend/API and database network paths.
- Keep database ports private and protect credentials.
- Nginx reverse-proxy hardening, TLS, and security headers.
- OWASP application and API security testing.
- Container image and configuration assessment with Trivy and Docker Bench.
- CI/CD checks for tests, dependencies, secrets, and container images.
- Document findings, remediation, and retesting evidence.

## Delivery plan

1. Validate Docker Compose configuration and build all images.
2. Test frontend-to-API connectivity and complete order workflow.
3. Add a controlled admin bootstrap process and verify role-based access.
4. Expand automated authentication and authorization tests.
5. Review and harden Docker, Nginx, database and application settings.
6. Run Trivy, Docker Bench and OWASP ZAP; remediate findings.
7. Add CI security checks and document test results.
8. Deploy to a Linux server/cloud environment only after validation and TLS configuration.

## Development principles

- The browser must never connect directly to MariaDB.
- SQL uses parameter binding for user-controlled values.
- The API calculates order prices from the database; it does not trust browser prices.
- Database writes for orders and line items use transactions.
- Never commit real passwords, tokens, private keys, or environment files.
- Scanner output is evidence for assessment, not proof that a system is secure.
- Test only systems and environments for which permission has been granted.

## Current status

The frontend, Flask API, MariaDB schema, authentication endpoints, admin API endpoints, and initial backend integration tests are present. Initial Dockerfiles, Nginx configuration, and Docker Compose deployment files have been committed. The Docker stack, frontend/API integration, admin bootstrap, full security test coverage, and security pipeline still require validation and completion.
