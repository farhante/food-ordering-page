# Shawarma House — Secure Food Ordering Platform

A practical full-stack restaurant ordering application built as a hands-on DevSecOps learning project, with a future path to real business use.

## Primary learning objective

Build a working application, then focus on Docker fundamentals and container security. API security and CI/CD pipeline security follow after the application and container foundations are understood.

## Planned technology stack

- **Frontend:** React + Vite
- **Backend:** Node.js + Express REST API
- **Database:** MariaDB
- **Web server / reverse proxy:** Nginx
- **Containerisation:** Docker and Docker Compose
- **Source control:** GitHub
- **Later security tooling:** Docker Bench for Security, Trivy, OWASP ZAP, and GitHub Actions security workflows

## Planned application capabilities

- Customer-facing responsive restaurant website
- Menu categories, product details, cart, and checkout
- Admin area to manage product names, descriptions, prices, photographs, availability, and restaurant information
- Database-backed products and orders
- Architecture that can later support multiple restaurant branches
- Backup and restore procedures

## Architecture

```text
Customer browser
      |
      v
Nginx (frontend hosting and /api reverse proxy)
      |
      v
Node.js / Express REST API
      |
      v
MariaDB
```

The browser will not connect directly to MariaDB. The API will validate requests and calculate order totals using prices stored in the database, not prices submitted by the browser.

## Delivery and learning phases

1. Build the React frontend and establish the project structure.
2. Build the MariaDB schema and Node.js API.
3. Add Nginx and validate the complete application locally.
4. Learn Docker images, containers, Dockerfiles, networks, volumes, and Compose.
5. Containerise Nginx, the API, and MariaDB as separate services.
6. Apply and validate Docker security controls: non-root users, Linux capabilities, read-only filesystems, `no-new-privileges`, seccomp, AppArmor/SELinux, resource limits, network isolation, and secrets handling.
7. Validate images and host configuration with Trivy and Docker Bench for Security.
8. Study API security and perform authorised tests against this lab application.
9. Add CI/CD security checks using GitHub Actions.
10. Document backup, restore, scaling, monitoring, and production-readiness considerations.

## Development principles

- Keep product content separate from frontend code so the owner can update it through the admin interface.
- Keep secrets out of Git; use environment variables and local ignored configuration files.
- Use database migrations or versioned schema scripts.
- Back up the database and uploaded media, and test restoration.
- Apply security controls incrementally and record evidence that each control works.
- The learning environment is not production-ready until authentication, authorisation, privacy, payment, backup, monitoring, and operational controls have been reviewed and tested.

## Current status

Project planning and repository setup. Implementation will proceed in small, testable steps.
