# System Architecture — Attendance Management System

**Version:** 1.0  
**Status:** Final  
**Author:** Principal Software Architect  
**Stack:** Flask · SQLAlchemy · PostgreSQL · Tailwind CSS · Alpine.js  
**Deployment:** Render (Backend) · Supabase (Database)  
**Last Updated:** 2026-07-10

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Folder Structure](#2-folder-structure)
3. [Layer Architecture](#3-layer-architecture)
4. [Request Lifecycle](#4-request-lifecycle)
5. [Authentication Architecture](#5-authentication-architecture)
6. [Validation Flow](#6-validation-flow)
7. [Error Handling Architecture](#7-error-handling-architecture)
8. [Logging Architecture](#8-logging-architecture)
9. [Configuration Strategy](#9-configuration-strategy)
10. [Testing Strategy](#10-testing-strategy)
11. [Frontend Architecture](#11-frontend-architecture)
12. [Architecture Review & Improvements](#12-architecture-review--improvements)

---

## 1. Architecture Overview

The system follows a strict layered architecture with six distinct layers. Each layer has a single responsibility and communicates only with the layer directly below it. This enforces Separation of Concerns, enables independent testing, and ensures business logic is not coupled to framework or infrastructure concerns.

### Layer Diagram

```
+-----------------------------------------------------------------+
|                     PRESENTATION LAYER                           |
|                                                                   |
|   +----------+     +----------------+     +-----------+           |
|   |  Routes   |--->|  Controllers    |--->| Templates |           |
|   |(URL only) |    |(req/res hand.)  |    |(Jinja2)   |           |
|   +----------+     +-------+--------+    +-----------+           |
+---------------------------+---------------------------------------+
|                    BUSINESS LAYER                                 |
|                            |                                      |
|   +-----------------------+--------------------------------+     |
|   |                   Services                              |     |
|   |   (Business rules, orchestration, workflows)            |     |
|   +------+---------------+----------------+----------------+     |
|          |               |                |                       |
|   +------v------+ +------v-------+ +-----v-------+              |
|   | Validators   | |  Exceptions  | |  Schemas     |              |
|   +-------------+ +--------------+ +-------------+              |
+-----------------------------------------------------------------+
|                   DATA ACCESS LAYER                              |
|                                                                   |
|   +-----------------------------------------------------------+  |
|   |                     Repositories                           |  |
|   |          (Database queries, data transformation)            |  |
|   +-----------------------------------------------------------+  |
+-----------------------------------------------------------------+
|                   PERSISTENCE LAYER                              |
|                                                                   |
|   +-----------------------+   +---------------------------+      |
|   |   SQLAlchemy Models    |   |  Alembic Migrations      |      |
|   |   (ORM definitions)    |   |  (Schema versioning)     |      |
|   +-----------------------+   +---------------------------+      |
+-----------------------------------------------------------------+
|                 INFRASTRUCTURE LAYER                              |
|                                                                   |
|   +------+ +----------+ +-----------+ +------+ +--------+       |
|   |Config | |Extensions| |Middlewares| |Logger| |Security|       |
|   +------+ +----------+ +-----------+ +------+ +--------+       |
+-----------------------------------------------------------------+
|                     EXTERNAL                                     |
|                                                                   |
|   +------------------+   +--------------------+                  |
|   |  PostgreSQL       |   |  Render (Hosting)  |                  |
|   |  (Supabase)       |   |                    |                  |
|   +------------------+   +--------------------+                  |
+-----------------------------------------------------------------+
```

### Communication Rules

| Rule | Description |
|---|---|
| Routes call Controllers only | Routes never call Services or Repositories directly. |
| Controllers call Services only | Controllers never call Repositories directly. |
| Services call Repositories | Services orchestrate business logic and use Repositories for data. |
| Repositories call Models | Repositories translate between service requests and ORM operations. |
| Models know nothing above them | Models have no references to Repositories, Services, or Controllers. |
| Exceptions flow upward | Services raise domain exceptions; Controllers catch and convert to HTTP responses. |
| Validators called by Controllers | Controllers validate before calling Services. |


---

## 2. Folder Structure

### 2.1 Complete Tree

```
attendance_management_system/
+-- app/
|   +-- __init__.py                        # App factory (create_app)
|   +-- routes/                            # URL registration only
|   |   +-- __init__.py
|   |   +-- auth_routes.py
|   |   +-- dashboard_routes.py
|   |   +-- group_routes.py
|   |   +-- leader_routes.py
|   |   +-- soldier_routes.py
|   |   +-- attendance_routes.py
|   |   +-- audit_routes.py
|   +-- controllers/                       # Request/response handling
|   |   +-- __init__.py
|   |   +-- auth_controller.py
|   |   +-- dashboard_controller.py
|   |   +-- group_controller.py
|   |   +-- leader_controller.py
|   |   +-- soldier_controller.py
|   |   +-- attendance_controller.py
|   |   +-- audit_controller.py
|   +-- services/                          # Business logic
|   |   +-- __init__.py
|   |   +-- auth_service.py
|   |   +-- group_service.py
|   |   +-- leader_service.py
|   |   +-- soldier_service.py
|   |   +-- attendance_service.py
|   |   +-- dashboard_service.py
|   |   +-- audit_service.py
|   +-- repositories/                      # Data access
|   |   +-- __init__.py
|   |   +-- base_repository.py
|   |   +-- administrator_repository.py
|   |   +-- group_repository.py
|   |   +-- leader_repository.py
|   |   +-- soldier_repository.py
|   |   +-- attendance_repository.py
|   |   +-- audit_repository.py
|   |   +-- login_attempt_repository.py
|   +-- models/                            # ORM definitions
|   |   +-- __init__.py
|   |   +-- mixins.py
|   |   +-- administrator.py
|   |   +-- group.py
|   |   +-- leader.py
|   |   +-- soldier.py
|   |   +-- attendance_record.py
|   |   +-- audit_log.py
|   |   +-- login_attempt.py
|   +-- schemas/                           # Data transfer structures
|   |   +-- __init__.py
|   |   +-- auth_schemas.py
|   |   +-- group_schemas.py
|   |   +-- leader_schemas.py
|   |   +-- soldier_schemas.py
|   |   +-- attendance_schemas.py
|   |   +-- audit_schemas.py
|   +-- validators/                        # Input validation
|   |   +-- __init__.py
|   |   +-- auth_validator.py
|   |   +-- group_validator.py
|   |   +-- leader_validator.py
|   |   +-- soldier_validator.py
|   |   +-- attendance_validator.py
|   +-- middlewares/                       # Request pipeline
|   |   +-- __init__.py
|   |   +-- session_middleware.py
|   |   +-- role_middleware.py
|   |   +-- csrf_middleware.py
|   |   +-- rate_limit_middleware.py
|   |   +-- timezone_middleware.py
|   |   +-- security_headers_middleware.py
|   +-- exceptions/                        # Domain exceptions
|   |   +-- __init__.py
|   |   +-- base_exception.py
|   |   +-- auth_exceptions.py
|   |   +-- validation_exceptions.py
|   |   +-- business_exceptions.py
|   |   +-- not_found_exceptions.py
|   +-- utils/                             # Shared utilities
|   |   +-- __init__.py
|   |   +-- security.py
|   |   +-- datetime_utils.py
|   |   +-- pagination.py
|   |   +-- template_helpers.py
|   +-- extensions/                        # Flask extension init
|   |   +-- __init__.py
|   |   +-- database.py
|   |   +-- login_manager.py
|   |   +-- migrate.py
|   |   +-- bcrypt.py
|   |   +-- csrf.py
|   +-- logging/                           # Logging infrastructure
|   |   +-- __init__.py
|   |   +-- app_logger.py
|   |   +-- audit_logger.py
|   |   +-- error_logger.py
|   +-- templates/                         # Jinja2 templates
|   |   +-- layouts/
|   |   |   +-- base.html
|   |   |   +-- admin_layout.html
|   |   |   +-- leader_layout.html
|   |   +-- auth/
|   |   |   +-- admin_login.html
|   |   |   +-- leader_login.html
|   |   +-- dashboard/
|   |   |   +-- admin_dashboard.html
|   |   |   +-- leader_dashboard.html
|   |   +-- groups/
|   |   |   +-- list.html
|   |   |   +-- create.html
|   |   |   +-- edit.html
|   |   |   +-- _form.html
|   |   +-- leaders/
|   |   |   +-- list.html
|   |   |   +-- create.html
|   |   |   +-- edit.html
|   |   |   +-- change_pin.html
|   |   |   +-- _form.html
|   |   +-- soldiers/
|   |   |   +-- list.html
|   |   |   +-- create.html
|   |   |   +-- edit.html
|   |   |   +-- move.html
|   |   |   +-- _form.html
|   |   +-- attendance/
|   |   |   +-- record.html
|   |   |   +-- history.html
|   |   |   +-- _soldier_row.html
|   |   +-- audit/
|   |   |   +-- list.html
|   |   +-- errors/
|   |   |   +-- 403.html
|   |   |   +-- 404.html
|   |   |   +-- 429.html
|   |   |   +-- 500.html
|   |   +-- components/
|   |       +-- navbar.html
|   |       +-- sidebar.html
|   |       +-- pagination.html
|   |       +-- modal.html
|   |       +-- flash_messages.html
|   |       +-- table.html
|   |       +-- form_field.html
|   |       +-- attendance_status_badge.html
|   +-- static/                            # Frontend assets
|       +-- css/
|       |   +-- app.css
|       +-- js/
|       |   +-- app.js
|       |   +-- components/
|       |       +-- attendance_form.js
|       |       +-- dashboard_stats.js
|       |       +-- confirm_modal.js
|       |       +-- search_filter.js
|       +-- img/
|           +-- logo.svg
|           +-- favicon.ico
+-- config/                                # Configuration classes
|   +-- __init__.py
|   +-- default.py
|   +-- development.py
|   +-- production.py
|   +-- testing.py
+-- migrations/                            # Alembic (auto-generated)
|   +-- versions/
|   +-- env.py
|   +-- script.py.mako
|   +-- alembic.ini
+-- tests/                                 # Test suite
|   +-- __init__.py
|   +-- conftest.py
|   +-- unit/
|   |   +-- __init__.py
|   |   +-- services/
|   |   |   +-- test_auth_service.py
|   |   |   +-- test_group_service.py
|   |   |   +-- test_leader_service.py
|   |   |   +-- test_soldier_service.py
|   |   |   +-- test_attendance_service.py
|   |   |   +-- test_dashboard_service.py
|   |   |   +-- test_audit_service.py
|   |   +-- validators/
|   |   |   +-- test_auth_validator.py
|   |   |   +-- test_group_validator.py
|   |   |   +-- test_leader_validator.py
|   |   |   +-- test_soldier_validator.py
|   |   |   +-- test_attendance_validator.py
|   |   +-- utils/
|   |       +-- test_security.py
|   |       +-- test_datetime_utils.py
|   |       +-- test_pagination.py
|   +-- integration/
|   |   +-- __init__.py
|   |   +-- repositories/
|   |   |   +-- test_administrator_repository.py
|   |   |   +-- test_group_repository.py
|   |   |   +-- test_leader_repository.py
|   |   |   +-- test_soldier_repository.py
|   |   |   +-- test_attendance_repository.py
|   |   |   +-- test_audit_repository.py
|   |   |   +-- test_login_attempt_repository.py
|   |   +-- routes/
|   |       +-- test_auth_routes.py
|   |       +-- test_dashboard_routes.py
|   |       +-- test_group_routes.py
|   |       +-- test_leader_routes.py
|   |       +-- test_soldier_routes.py
|   |       +-- test_attendance_routes.py
|   |       +-- test_audit_routes.py
|   +-- fixtures/
|       +-- __init__.py
|       +-- factories.py
|       +-- sample_data.py
+-- scripts/                               # Operational scripts
|   +-- seed_admin.py
|   +-- seed_demo_data.py
|   +-- cleanup_login_attempts.py
|   +-- export_attendance.py
+-- docs/
|   +-- PROJECT_ANALYSIS.md
|   +-- DATABASE_DESIGN.md
|   +-- SYSTEM_ARCHITECTURE.md
+-- .env.example
+-- .gitignore
+-- requirements.txt
+-- Procfile
+-- runtime.txt
+-- README.md
```

### 2.2 Folder Responsibilities

#### `app/` - Application Root

| What belongs | What must never be placed here |
|---|---|
| App factory (create_app), blueprint registration, error handler registration, context processors | Business logic, database queries, model definitions |

#### `app/routes/` - URL Registration Only

Each file defines one Flask Blueprint and maps URL patterns to controller methods. No business logic. No request parsing. These files are the thinnest layer in the system.

**Purpose:** Single source of truth for every URL in the application.

| What belongs | What must never be placed here |
|---|---|
| Blueprint creation, @bp.route() decorators, delegation to controller methods | Business logic, database calls, template rendering decisions, request data parsing |

#### `app/controllers/` - Request/Response Handling

Controllers parse the incoming request, call validators, invoke the appropriate service method, and return a response (rendered template or redirect). They are the bridge between HTTP and the business layer.

**Purpose:** Translate HTTP requests into service calls and service results into HTTP responses.

| What belongs | What must never be placed here |
|---|---|
| Request data extraction (request.form, request.args), validator invocation, service invocation, template rendering, redirects, flash messages, session management | Business rules, database queries, URL pattern definitions |

#### `app/services/` - Business Logic

Services contain all business rules, workflows, and decision logic. They are framework-agnostic (no Flask imports). They orchestrate multiple repository calls and enforce domain constraints.

**Purpose:** Encapsulate all business rules as isolated, testable units.

| What belongs | What must never be placed here |
|---|---|
| Business rule enforcement, cross-entity orchestration, transaction management, audit log creation, date boundary checks, authorization decisions | HTTP request/response objects, template rendering, URL generation, database query logic |

#### `app/repositories/` - Data Access

Repositories encapsulate database query logic. Each repository is responsible for one entity type. They translate between the ORM and the service layer.

**Purpose:** Isolate all database interaction behind a clean interface.

| What belongs | What must never be placed here |
|---|---|
| SQLAlchemy queries (session.query(), filter(), join()), CRUD operations, aggregate queries for dashboards | Business rules, HTTP concerns, validation logic |

#### `app/models/` - ORM Definitions

SQLAlchemy model classes defining table schemas, relationships, constraints, and indexes. No business logic.

**Purpose:** Declarative database schema representation.

| What belongs | What must never be placed here |
|---|---|
| Column definitions, relationship definitions, table metadata, mixin classes (TimestampMixin, SoftDeleteMixin) | Business logic, validation rules, query methods (use repositories instead), Flask-specific code |

#### `app/schemas/` - Data Transfer Structures

Plain Python dataclasses defining the shape of data exchanged between layers. They are NOT ORM models.

**Purpose:** Define formal contracts for data passing between layers.

| What belongs | What must never be placed here |
|---|---|
| Login credentials structure, group create/edit data, soldier create/edit data, attendance record data, audit search filters | Business logic, database column definitions, validation rules (use validators) |

#### `app/validators/` - Input Validation

Validators perform field-level and cross-field validation. They check type, format, requiredness, length, and business-level field constraints.

**Purpose:** Ensure all input meets domain rules before reaching the service layer.

| What belongs | What must never be placed here |
|---|---|
| Field presence checks, length validation, format validation (email, PIN digits), cross-field validation (justification required with absent_justified), uniqueness checks that require database lookups | Business workflow logic, template rendering, HTTP concerns |

#### `app/middlewares/` - Request Pipeline

Middleware components hook into Flask before_request and after_request events to handle cross-cutting concerns.

**Purpose:** Handle concerns that apply to every request or groups of requests.

| What belongs | What must never be placed here |
|---|---|
| Session loading, CSRF token validation, rate limiting checks, timezone context setting, security header injection, role-based access decorators | Business logic, request parsing, response rendering |

#### `app/exceptions/` - Domain Exceptions

Custom exception classes that represent domain-level error conditions. Each exception carries an HTTP status code and a user-facing message.

**Purpose:** Provide a consistent exception hierarchy for the business layer.

| What belongs | What must never be placed here |
|---|---|
| BaseAppException (base class), InvalidCredentialsError, AccountLockedError, ValidationError, BusinessRuleError, GroupNotEmptyError, DuplicateMilitaryNumberError, EntityNotFoundError | HTTP response handling, template rendering, logging configuration |

#### `app/utils/` - Shared Utilities

Stateless utility functions used across the application.

**Purpose:** Eliminate code duplication by providing reusable helper functions.

| What belongs | What must never be placed here |
|---|---|
| Password hashing/verification, PIN hashing/verification, timezone conversion functions, date boundary calculation, pagination helpers, Jinja2 template filters and globals | Business rules, database queries, HTTP request handling |

#### `app/extensions/` - Flask Extension Initialization

Initializes Flask extensions in a dedicated module to avoid circular imports.

**Purpose:** Separate extension setup from the app factory, enabling clean imports across the application.

| What belongs | What must never be placed here |
|---|---|
| SQLAlchemy instance, LoginManager instance, Migrate instance, Bcrypt instance, CSRFProtect instance | Application configuration, route definitions, business logic |

#### `app/logging/` - Logging Infrastructure

Configures application logging, audit trail writing, and error logging.

**Purpose:** Centralize all logging configuration and provide structured logging interfaces.

| What belongs | What must never be placed here |
|---|---|
| Application logger configuration (stdout/file), audit logger service (writes to audit_logs table), error logger configuration (separate file/stdout), log format definitions | Business logic, HTTP handling |

#### `app/templates/` - Jinja2 Templates

HTML templates organized by feature. Uses Jinja2 inheritance with base layouts, feature-specific templates, and reusable components.

**Purpose:** Separate presentation markup from application logic.

| What belongs | What must never be placed here |
|---|---|
| Base layouts, admin/leader layouts, feature pages, reusable components (navbar, sidebar, modal, pagination), error pages | Business logic, data access, URL patterns |

#### `app/static/` - Frontend Assets

CSS, JavaScript, and images served directly to the browser.

**Purpose:** Provide client-side styling and interactivity.

| What belongs | What must never be placed here |
|---|---|
| Custom CSS files, Alpine.js initialization and components, images (logo, favicon) | Server-side logic, templates, configuration |

---

## 3. Layer Architecture

### 3.1 Presentation Layer

**Composed of:** `routes/`, `controllers/`, `templates/`, `static/`

**Responsibility:** Handle HTTP communication. Receive requests, validate input, invoke the business layer, and render responses.

**Layer Rules:**
- Routes define URL patterns and delegate to controllers.
- Controllers parse request data, call validators, invoke services, and render templates.
- Controllers must never contain business logic or database queries.
- Templates use Jinja2 inheritance and are organized by feature.
- Static assets are served via Flask static file serving (or CDN in production).

**Dependencies:** Presentation depends on Business Layer (Services).

### 3.2 Business Layer

**Composed of:** `services/`, `validators/`, `exceptions/`, `schemas/`

**Responsibility:** Enforce all business rules, coordinate workflows, and ensure data integrity. This is the core of the application.

**Layer Rules:**
- Services contain NO Flask-specific imports (no request, session, url_for, redirect, render_template).
- Services receive plain data (schemas/dataclasses) and return plain data.
- Services are responsible for transaction boundaries.
- Services raise domain exceptions from `exceptions/` for error conditions.
- Validators perform input validation before services are called.
- Schemas define data contracts between layers.

**Dependencies:** Business Layer depends on Data Access Layer (Repositories).

### 3.3 Data Access Layer

**Composed of:** `repositories/`

**Responsibility:** Abstract all database interaction behind a clean interface. Each repository handles queries for one entity type.

**Layer Rules:**
- Repositories receive query parameters and return ORM objects or plain data.
- Repositories do NOT contain business logic.
- Repositories manage query construction, filtering, sorting, and pagination.
- BaseRepository provides generic CRUD operations to avoid duplication.

**Dependencies:** Data Access Layer depends on Persistence Layer (Models).

### 3.4 Persistence Layer

**Composed of:** `models/`, `migrations/`

**Responsibility:** Define database schema through SQLAlchemy ORM models and manage schema changes via Alembic migrations.

**Layer Rules:**
- Models define columns, relationships, constraints, and indexes only.
- Models use mixins (TimestampMixin, SoftDeleteMixin) for shared behavior.
- Migrations are auto-generated by Alembic and hand-reviewed before commit.
- Models have no imports from layers above them.

**Dependencies:** Persistence Layer depends on Infrastructure Layer (extensions/database.py for the db object).

### 3.5 Infrastructure Layer

**Composed of:** `config/`, `extensions/`, `middlewares/`, `logging/`, `utils/`

**Responsibility:** Provide cross-cutting infrastructure: configuration, Flask extension initialization, request middleware pipeline, logging, and shared utility functions.

**Layer Rules:**
- Infrastructure components are imported by all other layers.
- Configuration is environment-specific and loaded at startup.
- Middleware hooks into Flask request lifecycle for cross-cutting concerns.
- Utilities remain stateless and reusable.

**Dependencies:** Infrastructure Layer has minimal external dependencies; it configures external connections.

---

## 4. Request Lifecycle

### 4.1 Sequence Diagram

```
Browser         Flask          Middleware      Controller      Validator       Service        Repository     Database
  |               |               |               |               |               |               |               |
  |--- HTTP GET -->|              |               |               |               |               |               |
  |               |-- before_request -->|        |               |               |               |               |
  |               |               |-- session load --|           |               |               |               |
  |               |               |-- CSRF check (POST)          |               |               |               |
  |               |               |-- rate limit check           |               |               |               |
  |               |               |-- timezone set               |               |               |               |
  |               |<---- proceed --|           |                  |               |               |               |
  |               |               |           |                   |               |               |               |
  |               |--- route match --->|      |                   |               |               |               |
  |               |               |           |                   |               |               |               |
  |               |               |           |-- parse request --|               |               |               |
  |               |               |           |-- call validator -|-> validate()   |               |               |
  |               |               |           |<-- data/errors ---|               |               |               |
  |               |               |           |                   |               |               |               |
  |               |               |           |--- if valid: -----|               |               |               |
  |               |               |           |   call service ---|-> execute()   |               |               |
  |               |               |           |                   |               |               |               |
  |               |               |           |                   |   enforce     |               |               |
  |               |               |           |                   |   business    |               |               |
  |               |               |           |                   |   rules       |               |               |
  |               |               |           |                   |               |               |               |
  |               |               |           |                   |   call repo ->|-> query()    |-> SQL        |
  |               |               |           |                   |               |<-- results ---|               |
  |               |               |           |                   |<-- data ------|               |               |
  |               |               |           |<-- result -------|               |               |               |
  |               |               |           |                   |               |               |               |
  |               |               |           |--- render temp --|               |               |               |
  |               |               |<---- response ----|          |               |               |               |
  |               |-- after_request -->|        |                  |               |               |               |
  |               |               |-- security headers --|        |               |               |               |
  |               |               |-- session save     |          |               |               |               |
  |               |<---- HTTP Response ---|         |              |               |               |               |
  |<-- render ----|               |               |               |               |               |               |
```

### 4.2 Step-by-Step Walkthrough

#### Step 1: Browser sends HTTP request
- User submits a form or navigates to a URL.
- Browser sends GET or POST request over HTTPS.

#### Step 2: Flask receives the request
- Gunicorn/WSGI server passes the request to the Flask application.
- Flask creates a request context.

#### Step 3: Middleware chain executes (before_request)
**Execution order:**
1. **Session Middleware:** Loads the user session from the signed cookie. Restores the authenticated user identity (or sets anonymous).
2. **Timezone Middleware:** Determines the server timezone from configuration and makes it available to the application.
3. **CSRF Middleware (POST/PUT/DELETE only):** Validates the CSRF token. If invalid, aborts with 400 and logs a warning.
4. **Rate Limit Middleware (auth routes only):** Checks the login_attempts table for excessive failed attempts. If locked out, returns 429.

#### Step 4: Route matching
- Flask matches the request URL against registered routes.
- Dispatches to the appropriate route handler in `routes/`.

#### Step 5: Route delegates to Controller
- The route file calls the corresponding controller method.
- The controller receives no parameters from the route beyond URL variables.

#### Step 6: Controller parses input
- GET: extracts query parameters from `request.args`.
- POST: extracts form data from `request.form` or `request.files`.
- URL parameters are passed from the route.

#### Step 7: Controller calls Validator
- The controller instantiates the appropriate validator.
- Validator checks field constraints (type, length, format, required, cross-field rules).
- Validator may call repositories for existence/lookup validation (e.g., military number already exists).
- **Success:** Returns validated, sanitized data (schema object).
- **Failure:** Returns validation errors. Controller re-renders the form with error messages.

#### Step 8: Controller calls Service
- The controller passes the validated schema to the service layer.
- The controller catches domain exceptions from the service.

#### Step 9: Service enforces business rules
- The service validates business-level rules:
  - Soldier can be moved only if target group exists.
  - Attendance can only be recorded for today (server date).
  - Group can be deleted only if no soldiers are assigned.
  - Leader PIN change requires confirmation.
  - etc. (see PROJECT_ANALYSIS.md for all business rules)

#### Step 10: Service calls Repository
- The service calls one or more repository methods.
- The service manages database transactions (commit on success, rollback on failure).
- The service creates audit log entries for admin actions.

#### Step 11: Repository executes query
- The repository builds and executes SQLAlchemy queries.
- Results returned as ORM objects or plain dictionaries.

#### Step 12: Results propagate back
- **Repository** returns data to **Service**.
- **Service** returns result to **Controller**.

#### Step 13: Controller renders response
- **GET (success):** Controller renders Jinja2 template with data.
- **POST (success):** Controller sets flash message and redirects.
- **POST (failure):** Controller re-renders the form with validation errors and previously submitted values.

#### Step 14: Middleware chain executes (after_request)
1. **Security Headers Middleware:** Injects HSTS, X-Content-Type-Options, X-Frame-Options, Content-Security-Policy headers.
2. Session is saved to the response cookie.

#### Step 15: Browser receives and renders response
- Browser parses HTML, loads Tailwind CSS and Alpine.js from CDN or static files.
- Alpine.js initializes components on the page.
- User sees the rendered page.

---

## 5. Authentication Architecture

### 5.1 Two Authentication Systems

The system has two entirely separate authentication mechanisms, one for each role.

#### Administrator Authentication (email + password)

| Property | Specification |
|---|---|
| Method | Session-based with Flask-Login |
| Identity | Email (unique) + bcrypt-hashed password |
| Session storage | Signed cookie (Flask-Login default) |
| Session duration | 8 hours absolute maximum |
| Idle timeout | 30 minutes (configurable) |
| Rate limiting | 5 failed attempts in 15 minutes |
| Lockout | Temporary lockout for 15 minutes |
| Post-login redirect | Admin Dashboard |

#### Leader Authentication (4-digit PIN)

| Property | Specification |
|---|---|
| Method | Session-based with Flask-Login (custom loader) |
| Identity | PIN (4-digit numeric, bcrypt-hashed) |
| Session storage | Signed cookie |
| Session duration | 8 hours absolute maximum |
| Idle timeout | 30 minutes (configurable) |
| Rate limiting | 5 failed attempts in 15 minutes |
| Lockout | Account-level lockout via locked_until column |
| Post-login redirect | Leader Dashboard (scoped to own group) |

### 5.2 Administrator Authentication Flow

```
Login Page
    |
    v
[POST /auth/admin/login]
    |
    v
Controller: auth_controller.admin_login()
    |-- Validator: validate email format, password not empty
    |
    v
Service: auth_service.authenticate_admin(email, password)
    |-- Repository: administrator_repository.find_by_email(email)
    |       |-- If not found: raise InvalidCredentialsError
    |-- Repository: login_attempt_repository.count_recent_failures(email, window=15min)
    |       |-- If >= 5: raise AccountLockedError
    |-- bcrypt.check_password_hash(stored_hash, password)
    |       |-- If mismatch: log attempt -> login_attempt_repository.create(identifier, success=False)
    |       |-- If match: log attempt -> login_attempt_repository.create(identifier, success=True)
    |-- Repository: administrator_repository.update_last_login(admin.id)
    |-- Returns: authenticated Administrator object
    |
    v
Controller: login_user(admin)  # Flask-Login
    |-- Sets session cookie
    |-- Redirects to admin dashboard
```

### 5.3 Leader Authentication Flow

```
Login Page
    |
    v
[POST /auth/leader/login]
    |
    v
Controller: auth_controller.leader_login()
    |-- Validator: validate exactly 4 digits
    |
    v
Service: auth_service.authenticate_leader(pin)
    |-- Repository: leader_repository.find_active_leaders()
    |       (Returns list of leaders. PIN alone cannot identify which leader --
    |        system checks all active leaders or uses a lookup strategy)
    |       |
    |       Alternative A: Leader enters group code + PIN (more secure)
    |       Alternative B: System iterates through active leaders to verify PIN
    |       Alternative C: PIN is unique across all leaders (enforced)
    |
    |-- For this design: PIN must be unique. Repository finds leader by PIN hash.
    |       |-- If not found: raise InvalidCredentialsError
    |-- Check if account is locked (locked_until > now())
    |       |-- If locked: raise AccountLockedError
    |-- bcrypt.check_password_hash(stored_pin_hash, pin)
    |       |-- If mismatch: increment failed_login_attempts
    |       |       |-- If failed_login_attempts >= 5: set locked_until = now + 15min
    |       |       |-- raise InvalidCredentialsError
    |       |-- If match: reset failed_login_attempts = 0
    |-- Repository: leader_repository.update_last_login(leader.id)
    |-- Returns: authenticated Leader object (with group_id)
    |
    v
Controller: login_user(leader)  # Flask-Login
    |-- Session stores: leader_id, group_id, role='leader'
    |-- Redirects to leader dashboard
```

### 5.4 Session Management

| Property | Implementation |
|---|---|
| Flask-Login | `login_user(user)` creates the session |
| User loader | `@login_manager.user_loader` loads user by ID from database |
| Anonymous user | `@login_manager.unauthorized_handler` redirects to login page |
| Role storage | Stored in Flask session under a custom key (not Flask-Login's user_loader) to avoid DB hit on every request |
| Logout | `logout_user()` clears session; session cookie is deleted client-side |

**Session data structure:**
```json
{
  "_user_id": "uuid",
  "_fresh": true,
  "_id": "...",
  "role": "admin" | "leader",
  "group_id": "uuid | null",
  "created_at": 1720543200
}
```

### 5.5 Authorization (Permission Checks)

#### Decorator Pattern

Authorization is enforced via decorators applied at the controller level.

| Decorator | Effect |
|---|---|
| `@login_required` | Checks user is authenticated. Redirects to login if not. |
| `@admin_required` | Checks authenticated user role is 'admin'. Returns 403 if not. |
| `@leader_required` | Checks authenticated user role is 'leader'. Returns 403 if not. |
| `@group_access` | Checks leader's group_id matches the group_id in the URL. Returns 403 if mismatch. |

#### Authorization Enforcement Points

1. **Route level:** `@admin_required` / `@leader_required` decorators on every route.
2. **Service level:** Services check authorization for sensitive operations (e.g., only admin can delete groups).
3. **Repository level:** Repositories do NOT enforce authorization (they trust the service layer).

**Critical rule:** Authorization must be enforced server-side. Frontend hiding of UI elements is for UX only, never for security.

### 5.6 No Cross-Role Access

- A logged-in Administrator cannot access leader routes and vice versa.
- The `@admin_required` and `@leader_required` decorators are mutually exclusive.
- A Leader's session is scoped to exactly one group_id. Every group-related query by the leader filters by this group_id.

---

## 6. Validation Flow

### 6.1 Three-Layer Validation Strategy

```
Client-side (UX only)         Browser (Alpine.js)
        |
        |  (fast feedback, no security)
        v
Server-side (Business)        Flask (Validators + Services)
        |
        |  (security + business rules)
        v
Database-level (Integrity)    PostgreSQL (Constraints)
        |
        (last line of defense)
```

### 6.2 Client-Side Validation (Alpine.js)

**Purpose:** Provide immediate feedback to the user without a round trip.

**Implementation:** Alpine.js event handlers (`@input`, `@change`, `@submit`).

| Field | Validation | Behavior |
|---|---|---|
| Admin email | Format check (@ and . required) | Red border + inline message on blur |
| Password | Not empty | Red border on submit |
| Leader PIN | Exactly 4 digits, numeric only | Mask input, character counter |
| Group name | Not empty | Disable submit button until valid |
| Military number | Not empty | Required indicator |
| Attendance status | One option must be selected | Prevent form submission if none |
| Justification reason | Required when status = "Absent (Justified)" | Show/hide reason field via x-show; require non-empty |

**Limitations:** Client-side validation can be bypassed. It exists for UX only. All validation is repeated server-side.

### 6.3 Server-Side Validation (Validators + Services)

#### Phase 1: Field Validation (Validators)

**Purpose:** Check individual field constraints. Fast-fail before calling services.

Each validator is a class with methods for different operations.

```
auth_validator.py
  - validate_admin_login(data) -> ValidatedData | ValidationErrors
  - validate_leader_login(data) -> ValidatedData | ValidationErrors

group_validator.py
  - validate_create(data) -> ValidatedData | ValidationErrors
  - validate_update(data) -> ValidatedData | ValidationErrors
  - validate_deletion(group_id) -> ValidationErrors | None

soldier_validator.py
  - validate_create(data) -> ValidatedData | ValidationErrors
  - validate_update(data) -> ValidatedData | ValidationErrors
  - validate_move(soldier_id, new_group_id) -> ValidationErrors | None

attendance_validator.py
  - validate_bulk_record(data) -> ValidatedData | ValidationErrors
  - validate_modification(record_id, data, attendance_date) -> ValidationErrors | None
```

**Validation checks performed:**
- Required field presence
- String length constraints
- Format validation (email regex, 4-digit PIN regex)
- Numeric range checks
- Allowed value checks (status enum)
- Cross-field logic (justification required with absent_justified)
- Entity existence checks (group_id references real group, soldier_id references real soldier)

#### Phase 2: Business Rule Validation (Services)

**Purpose:** Check multi-entity and workflow-level business rules.

| Rule | Service | Method |
|---|---|---|
| Group can be deleted only if no soldiers assigned | GroupService | `delete_group()` checks soldier count |
| Military number must be unique | SoldierService | `create_soldier()` queries for duplicate |
| Attendance only for today | AttendanceService | `record_attendance()` checks server date |
| Past attendance immutable | AttendanceService | `modify_attendance()` rejects past dates |
| One attendance per soldier per day | AttendanceService | `record_attendance()` checks for existing record |
| Leader assigned to one group only | LeaderService | `create_leader()` checks group_id is unused |
| Group change preserves today attendance | SoldierService | `move_group()` does not alter today's attendance |

### 6.4 Database-Level Validation (Constraints)

**Purpose:** Last line of defense. Enforces data integrity regardless of application behavior.

| Constraint | Type | Enforcement |
|---|---|---|
| email UNIQUE | UNIQUE index | Duplicate admin email rejected |
| military_number UNIQUE | UNIQUE index | Duplicate military number rejected |
| name UNIQUE (groups) | UNIQUE index | Duplicate group name rejected |
| attendance_date + soldier_id UNIQUE | UNIQUE index | Two records for same soldier same day rejected |
| status IN (...valid values) | CHECK constraint | Invalid status rejected |
| justification logic | CHECK constraint | Missing/excess reason rejected |
| group_id FK | FOREIGN KEY | Invalid group reference rejected |
| soldier_id FK | FOREIGN KEY | Invalid soldier reference rejected |
| recorded_by_leader_id FK | FOREIGN KEY | Invalid leader reference rejected |
| attendance_date <= CURRENT_DATE | CHECK constraint | Future attendance rejected |

### 6.5 Validation Error Response Flow

```
Validator returns errors
        |
        v
Controller checks: if errors:
        |
        v
Controller re-renders template with:
  1. Previously submitted values (form state preserved)
  2. Per-field error messages
  3. Flash message summarizing the error count
        |
        v
Template displays errors:
  - Alpine.js highlights invalid fields (red border)
  - Error text shown below each invalid field
  - Summary banner at top of form
```


---

## 7. Error Handling Architecture

### 7.1 Exception Hierarchy

```
BaseAppException (HTTP status code, user message, log message)
  |
  +-- AuthenticationException (401)
  |     +-- InvalidCredentialsError
  |     +-- AccountLockedError
  |     +-- SessionExpiredError
  |
  +-- AuthorizationException (403)
  |     +-- InsufficientPermissionsError
  |     +-- GroupAccessDeniedError
  |
  +-- ValidationException (400)
  |     +-- FieldValidationError (field name, message, code)
  |     +-- CrossFieldValidationError
  |
  +-- BusinessException (409 / 422)
  |     +-- GroupNotEmptyError
  |     +-- DuplicateMilitaryNumberError
  |     +-- AttendanceAlreadyRecordedError
  |     +-- PastDateImmutableError
  |     +-- FutureDateNotAllowedError
  |     +-- InvalidGroupAssignmentError
  |     +-- GroupAlreadyHasLeaderError
  |
  +-- NotFoundException (404)
        +-- EntityNotFoundError (entity_type, entity_id)
```

### 7.2 Exception Properties

Every domain exception carries:

| Property | Type | Description |
|---|---|---|
| `status_code` | int | HTTP status code (400, 401, 403, 404, 409, 422, 500) |
| `user_message` | str | Message safe to display to the user |
| `log_message` | str | Detailed message for logging (may include internal details) |
| `context` | dict | Additional context for logging (entity IDs, request path) |

### 7.3 Error Handler Registration

Registered in `app/__init__.py` via Flask error handlers:

```python
def register_error_handlers(app):
    # Domain exceptions
    @app.errorhandler(InvalidCredentialsError)
    def handle_invalid_credentials(error):
        return render_template("errors/401.html", message=error.user_message), 401

    @app.errorhandler(AccountLockedError)
    def handle_account_locked(error):
        return render_template("errors/429.html", message=error.user_message), 429

    @app.errorhandler(ValidationException)
    def handle_validation(error):
        # Handled at controller level; this is a catch-all fallback
        return render_template("errors/400.html", message=error.user_message), 400

    @app.errorhandler(BusinessException)
    def handle_business_rule(error):
        flash(error.user_message, "error")
        return redirect(request.referrer or url_for("dashboard.index"))

    @app.errorhandler(EntityNotFoundError)
    def handle_not_found(error):
        return render_template("errors/404.html", message=error.user_message), 404

    @app.errorhandler(AuthorizationException)
    def handle_unauthorized(error):
        return render_template("errors/403.html", message=error.user_message), 403

    # HTTP-level errors
    @app.errorhandler(404)
    def handle_404(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def handle_500(error):
        app.logger.error(f"Unhandled exception: {error}")
        return render_template("errors/500.html"), 500

    @app.errorhandler(429)
    def handle_rate_limit(error):
        return render_template("errors/429.html"), 429
```

### 7.4 Error Handling by Category

| Error Category | Detected By | HTTP Status | User Experience | Logged? |
|---|---|---|---|---|
| Invalid credentials | AuthService | 401 | Generic error message (no hint about which field is wrong) | Yes (login_attempts table) |
| Account locked | AuthService | 429 | "Too many attempts. Try again later." | Yes |
| Session expired | SessionMiddleware | 401 | Redirect to login with message | No |
| CSRF token invalid | CSRFMiddleware | 400 | "Form expired. Please try again." | Yes (warning) |
| Validation error | Validator | 200 (re-render) | Inline per-field errors + summary | No |
| Business rule violation | Service | 409 | Flash message + redirect back | Yes (audit log for admin actions) |
| Entity not found | Repository/Service | 404 | "Resource not found." page | Yes (warning) |
| Authorization denied | Middleware/Service | 403 | "You do not have permission." page | Yes |
| Rate limited | RateLimitMiddleware | 429 | "Too many requests." page | Yes |
| Database connection failure | Repository | 500 | "Service unavailable." page | Yes (critical) |
| Unexpected exception | Flask | 500 | "Something went wrong." page | Yes (critical, with traceback) |

### 7.5 Flash Message Categories

| Category | CSS Class | Usage |
|---|---|---|
| `success` | Green background | CRUD operations completed successfully |
| `error` | Red background | Business rule violations, failed operations |
| `warning` | Yellow background | Non-blocking warnings (e.g., "Attendance was partially saved") |
| `info` | Blue background | Informational messages |

---

## 8. Logging Architecture

### 8.1 Log Types

| Log Type | Destination | Format | Retention | Purpose |
|---|---|---|---|---|
| Application logs | stdout / log file | Structured text | 30 days (file) | Debugging, monitoring, request tracing |
| Audit logs | audit_logs table (PostgreSQL) | Structured (JSONB) | Forever (never deleted) | Compliance, security review |
| Error logs | stderr / separate log file | Structured with traceback | 90 days | Incident investigation |

### 8.2 Application Logger

**Configuration:** Python logging module, configured in `app/logging/app_logger.py`.

**Format:**
```
[2026-07-10 08:30:15,123] [INFO] [auth_service:45] [req-abc123] Admin login successful: admin@example.com
```

**Log levels:**
| Level | Usage |
|---|---|
| DEBUG | Database queries, request parameters, detailed flow |
| INFO | Login/logout, CRUD operations, dashboard views |
| WARNING | Failed login attempts, rate limit triggers, not-found entities |
| ERROR | Database connection failures, unexpected exceptions, CSRF violations |
| CRITICAL | Application startup failures, database migration errors |

**Request ID:** Each request gets a UUID (`request_id`) generated in `before_request` and included in every log line for tracing.

### 8.3 Audit Logger

**Implementation:** `app/logging/audit_logger.py` wraps `AuditService.log_action()`.

**Triggered by:** Services (after successfully completing an administrator action).

**What is logged:**
| Action | entity_type | action_type | details |
|---|---|---|---|
| Soldier added | soldier | added | military_number, full_name, group_name |
| Soldier edited | soldier | edited | changed_fields, previous_values, new_values |
| Soldier deleted | soldier | deleted | military_number, full_name |
| Soldier group changed | soldier | group_changed | from_group, to_group |
| Group created | group | created | group_name |
| Group edited | group | edited | changed_fields |
| Group deleted | group | deleted | group_name |
| Leader created | leader | created | leader_name, group_name |
| Leader edited | leader | edited | changed_fields |
| Leader deleted | leader | deleted | leader_name |
| Leader PIN changed | leader | pin_changed | leader_name (never log the PIN) |

**Audit log entry structure:**
```json
{
  "administrator_id": "uuid",
  "action_type": "group_changed",
  "entity_type": "soldier",
  "entity_id": "uuid",
  "details": {
    "military_number": "12345",
    "full_name": "John Doe",
    "from_group": "Alpha",
    "to_group": "Bravo",
    "admin_name": "Jane Admin"
  },
  "ip_address": "192.168.1.1",
  "created_at": "2026-07-10T08:30:15Z"
}
```

**What is NEVER logged:**
- Leader PINs (in any form)
- Administrator passwords
- Personal sensitive data beyond what is required for the action

### 8.4 Error Logger

**Configuration:** Separate logger that writes to stderr with full traceback.

**Format:**
```
[2026-07-10 08:30:15,123] [ERROR] [soldier_service:120] [req-abc123] DuplicateMilitaryNumberError: Military number 12345 already exists
Traceback (most recent call last):
  ...
```

**Error aggregation:** In production, stderr output is captured by Render logging infrastructure and can be forwarded to external monitoring tools.

---

## 9. Configuration Strategy

### 9.1 Configuration Classes

```
config/
  +-- __init__.py        # Exports load_config() function
  +-- default.py         # Base config with defaults
  +-- development.py     # Dev environment overrides
  +-- production.py      # Production environment overrides
  +-- testing.py         # Test environment overrides
```

**Loading mechanism:**
```python
# config/__init__.py
import os
from dotenv import load_dotenv

load_dotenv()

def load_config():
    env = os.getenv("FLASK_ENV", "development")
    if env == "production":
        from config.production import ProductionConfig
        return ProductionConfig()
    elif env == "testing":
        from config.testing import TestingConfig
        return TestingConfig()
    else:
        from config.development import DevelopmentConfig
        return DevelopmentConfig()
```

### 9.2 Configuration Parameters

| Parameter | Source | Default (Dev) | Production | Sensitivity |
|---|---|---|---|---|
| SECRET_KEY | .env / env var | dev-secret-key | strong-random-key | HIGH |
| DATABASE_URL | .env / env var | postgresql://localhost:5432/ams_dev | Supabase URL | HIGH |
| FLASK_ENV | .env / env var | development | production | LOW |
| DEBUG | computed from FLASK_ENV | true | false | LOW |
| TIMEZONE | .env | UTC | UTC | LOW |
| BCRYPT_LOG_ROUNDS | default.py | 4 (dev) | 12 | LOW |
| SESSION_COOKIE_SECURE | computed | false | true | MEDIUM |
| SESSION_COOKIE_HTTPONLY | default.py | true | true | LOW |
| SESSION_COOKIE_SAMESITE | default.py | Lax | Lax | LOW |
| PERMANENT_SESSION_LIFETIME | default.py | 8 hours | 8 hours | MEDIUM |
| LOGIN_MAX_ATTEMPTS | default.py | 5 | 5 | LOW |
| LOGIN_LOCKOUT_MINUTES | default.py | 15 | 15 | LOW |
| DEFAULT_PAGE_SIZE | default.py | 25 | 25 | LOW |
| LOG_LEVEL | default.py | DEBUG (dev) | INFO (prod) | LOW |

### 9.3 Environment Variables (.env)

Stored in `.env` file (development) or Render environment variables (production).

```
FLASK_ENV=development
SECRET_KEY=dev-secret-key-change-in-production
DATABASE_URL=postgresql://user:password@localhost:5432/ams_dev
TIMEZONE=UTC
LOG_LEVEL=DEBUG
```

`.env.example` is committed to version control with placeholder values. `.env` is in `.gitignore`.

### 9.4 Sensitive Data Protection

| Data | Protection |
|---|---|
| Database URL | Environment variable, never hardcoded |
| SECRET_KEY | Environment variable, minimum 64 random characters in production |
| Admin passwords | bcrypt hash (cost factor 12 in production) |
| Leader PINs | bcrypt hash (cost factor 12 in production) |
| Session signing | HMAC-SHA256 using SECRET_KEY |

---

## 10. Testing Strategy

### 10.1 Test Pyramid

```
         /\
        /  \
       / E2E \        (Few: manual browser tests)
      /--------\
     /          \
    / Integration \   (Some: repository + route tests with real DB)
   /--------------\
  /                \
 /   Unit Tests     \  (Many: service + validator tests with mocks)
/--------------------\
```

### 10.2 Unit Tests

**Scope:** Individual classes and functions in isolation. Dependencies are mocked.

**Location:** `tests/unit/`

| Target | What is tested | Mocking |
|---|---|---|
| Services | Business rules, orchestration logic, exception raising | All repositories mocked |
| Validators | Field validation, cross-field logic, error message accuracy | Repository lookups mocked |
| Utils | Security functions (hash/verify), datetime calculations, pagination | Nothing (pure functions) |

**Test Framework:** pytest

**Pattern:** Given-When-Then

```python
# Example structure for service tests
class TestSoldierService:
    def test_move_group_does_not_affect_todays_attendance(self, mocker):
        # Given
        soldier = SoldierFactory(id=uuid4(), group_id=old_group_id)
        mock_repo = mocker.Mock(spec=SoldierRepository)
        mock_repo.find_by_id.return_value = soldier
        service = SoldierService(soldier_repo=mock_repo, attendance_repo=mocker.Mock())

        # When
        result = service.move_group(soldier.id, new_group_id)

        # Then
        assert result.group_id == new_group_id
        mock_repo.update_group.assert_called_once_with(soldier.id, new_group_id)
```

### 10.3 Integration Tests

**Scope:** Components working together with a real test database.

**Location:** `tests/integration/`

| Target | What is tested | Database |
|---|---|---|
| Repositories | CRUD operations, query correctness, constraint enforcement | PostgreSQL test database (or in-memory SQLite for speed) |
| Routes (via Flask test client) | Full request lifecycle: route -> controller -> service -> repository -> DB | PostgreSQL test database |

**Flask test client pattern:**
```python
class TestAuthRoutes:
    def test_admin_login_success(self, client, test_admin):
        response = client.post("/auth/admin/login", data={
            "email": "admin@example.com",
            "password": "correct-password"
        })
        assert response.status_code == 302  # redirect to dashboard
        assert "/dashboard/admin" in response.location

    def test_admin_login_failure(self, client):
        response = client.post("/auth/admin/login", data={
            "email": "admin@example.com",
            "password": "wrong-password"
        })
        assert response.status_code == 200  # re-render login page
        assert b"Invalid" in response.data
```

### 10.4 Test Fixtures

**Location:** `tests/fixtures/`

| File | Contents |
|---|---|
| `factories.py` | Factory Boy factories for all entities (AdministratorFactory, GroupFactory, LeaderFactory, etc.) |
| `sample_data.py` | Hardcoded sample data for quick test setup |

### 10.5 Test Coverage Targets

| Layer | Target Coverage |
|---|---|
| Services | 95%+ |
| Validators | 90%+ |
| Repositories | 85%+ |
| Controllers (routes) | 80%+ (happy path + main error paths) |
| Models | 100% on constraints and relationships |
| Utils | 100% |

### 10.6 Conftest Configuration

```python
# tests/conftest.py
@pytest.fixture(scope="session")
def app():
    """Create Flask app with testing configuration."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()

@pytest.fixture
def db_session(app):
    """Database session for test data setup."""
    with app.app_context():
        yield db.session
        db.session.rollback()
```


---

## 11. Frontend Architecture

### 11.1 Technology Choices

| Technology | Role | Delivery |
|---|---|---|
| HTML5 | Document structure | Server-rendered (Jinja2) |
| Tailwind CSS 3.4 | Utility-first styling | CDN or downloaded (no build step) |
| Alpine.js 3.14 | Reactive UI components | CDN via script tag |
| Jinja2 | Server-side template rendering | Flask default |

**Design Decision:** No Node.js build step. Tailwind is used via CDN (Play CDN for development, purge-enabled build for production). Alpine.js is loaded from CDN. This eliminates build tooling complexity and keeps deployment simple.

### 11.2 Template Inheritance Structure

```
base.html
  +-- admin_layout.html (extends base.html)
  |     +-- admin_dashboard.html
  |     +-- groups/list.html
  |     +-- groups/create.html
  |     +-- groups/edit.html
  |     +-- leaders/list.html
  |     +-- leaders/create.html
  |     +-- leaders/edit.html
  |     +-- leaders/change_pin.html
  |     +-- soldiers/list.html
  |     +-- soldiers/create.html
  |     +-- soldiers/edit.html
  |     +-- soldiers/move.html
  |     +-- attendance/history.html (admin view)
  |     +-- audit/list.html
  |
  +-- leader_layout.html (extends base.html)
        +-- leader_dashboard.html
        +-- attendance/record.html
        +-- attendance/history.html (leader view)
```

**base.html blocks:**
- `{% block head %}` - Meta tags, title, assets
- `{% block body_class %}` - CSS classes for layout
- `{% block content %}` - Main content area
- `{% block scripts %}` - Page-specific JavaScript

### 11.3 Alpine.js Component Architecture

Alpine.js provides reactive behavior without a full JavaScript framework. Components are defined inline using `x-data` and related directives.

| Component | File | Purpose | Data |
|---|---|---|---|
| Attendance Form | `attendance_form.js` | Bulk attendance recording with per-row status dropdowns and conditional reason fields | `{ soldiers: [], statuses: {}, reasons: {} }` |
| Dashboard Stats | `dashboard_stats.js` | Animated counter transitions for dashboard numbers | `{ current: 0, target: 0 }` |
| Confirm Modal | `confirm_modal.js` | Reusable confirmation dialog for destructive actions | `{ open: false, title: "", message: "", callback: null }` |
| Search Filter | `search_filter.js` | Client-side search/filter for tables | `{ query: "", filterField: "", items: [] }` |

**Example: Attendance Form Component Structure:**
```html
<div x-data="attendanceForm({{ soldiers|tojson }})">
  <template x-for="soldier in soldiers" :key="soldier.id">
    <div>
      <span x-text="soldier.full_name"></span>
      <select x-model="statuses[soldier.id]" @change="onStatusChange(soldier.id)">
        <option value="present">Present</option>
        <option value="absent_unjustified">Absent (Unjustified)</option>
        <option value="absent_justified">Absent (Justified)</option>
      </select>
      <input x-show="statuses[soldier.id] === 'absent_justified'"
             x-model="reasons[soldier.id]"
             type="text"
             placeholder="Reason (required)">
    </div>
  </template>
  <button @click="submit()" :disabled="!isValid()">Save Attendance</button>
</div>
```

### 11.4 Static Asset Loading

```
Development:
  - Tailwind CSS: CDN (play.tailwindcss.com)
  - Alpine.js: CDN (unpkg.com/alpinejs)
  - Custom CSS: /static/css/app.css (minimal)
  - Custom JS: /static/js/app.js + /static/js/components/*.js

Production:
  - Tailwind CSS: Self-hosted minified file (purged)
  - Alpine.js: CDN with SRI hash
  - Custom CSS: Minified and cached
  - Custom JS: Minified and bundled (simple concatenation)
```

---

## 12. Architecture Review & Improvements

### 12.1 Initial Weaknesses Identified

| # | Weakness | Layer | Severity | Resolution |
|---|---|---|---|---|
| W1 | Controller bloat risk | Presentation | Medium | Strict separation enforced: routes register URLs, controllers handle requests. Neither contains business logic or queries. Any controller exceeding 200 lines signals a need to extract a sub-controller or move logic to services. |
| W2 | Service layer can become a "god class" | Business | High | Each domain has its own service file (GroupService, SoldierService, etc.). Cross-cutting operations (e.g., moving a soldier requires soldier + attendance changes) are owned by the primary domain service. If cross-service orchestration grows complex, introduce an OrchestrationService or use a workflow pattern. |
| W3 | No dependency injection framework | Business | Low | Flask has no built-in DI. Services and repositories are instantiated manually in controllers. Mitigation: Use simple factories or pass dependencies through constructor injection. This keeps testability high (mocks can be injected). |
| W4 | Template duplication for admin vs leader views | Presentation | Medium | Admin and leader share some views (attendance history) but with different permissions. Mitigation: Use Jinja2 includes and conditional blocks (`{% if current_user.role == "admin" %}`) rather than duplicating templates. |
| W5 | Session-based auth with no refresh mechanism | Infrastructure | Medium | Sessions have an 8-hour absolute lifetime. No refresh-on-activity mechanism in v1. Acceptable for v1. Future: add sliding session expiration. |
| W6 | No request ID tracking in templates | Presentation | Low | Request IDs are logged server-side but not surfaced to the user. Could be useful for support. Future: display request ID in error pages and flash messages. |
| W7 | login_attempts table growth | Persistence | Medium | Addressed via periodic cleanup script (documented in DATABASE_DESIGN.md). |

### 12.2 Improvements Applied

| Improvement | Description |
|---|---|
| **Strict layer separation** | Routes -> Controllers -> Services -> Repositories -> Models. Each layer communicates only with the one directly below. No skipping layers. |
| **Exception hierarchy** | Domain exceptions carry HTTP status codes and user messages. Centralized error handlers convert exceptions to responses. No try/except sprawl. |
| **Validator isolation** | Validators are separate from services. Controllers call validators BEFORE services. This prevents invalid data from entering the business layer. |
| **Audit logging at service layer** | Services create audit log entries as part of their transaction. If the transaction rolls back, the audit log entry is also rolled back. This ensures consistency. |
| **Authorization decorators** | Reusable decorators (`@admin_required`, `@leader_required`, `@group_access`) applied at the controller level. Clear, testable, and auditable. |
| **Base repository pattern** | Generic CRUD operations in `BaseRepository` reduce duplication. Feature repositories extend the base for domain-specific queries. |
| **Form re-population on validation error** | Controllers pass submitted data back to the template on validation failure. Users don't lose input. |

### 12.3 Remaining Acceptable Trade-offs

| Trade-off | Rationale |
|---|---|
| No API layer | The system is HTML-only. No mobile app or third-party API is planned for v1 (per PROJECT_ANALYSIS.md Out of Scope). Adding an API later means adding a new presentation layer without changing services or repositories. |
| No Redis for sessions | Session data is stored in signed cookies (client-side). This works for the expected scale (<500 concurrent users). Redis would add infrastructure complexity for marginal benefit in v1. |
| No message queue | All operations are synchronous. The system has no background jobs in v1. Future: email notifications could use a queue. |
| No caching layer | Dashboard queries are the most expensive. Materialized views in PostgreSQL provide sufficient performance for v1. A Redis cache can be added if needed. |
| Tailwind via CDN in development | No build step keeps development iteration fast. Production uses a self-hosted, purged build for performance. |
| Single server deployment | Render web service + Supabase PostgreSQL. No load balancing, no read replicas. Acceptable for internal HR tool with <500 concurrent users. |

### 12.4 Performance Considerations

| Concern | Mitigation |
|---|---|
| Dashboard aggregation for large datasets | Materialized views in PostgreSQL (see DATABASE_DESIGN.md). |
| N+1 query pattern in attendance listing | Use SQLAlchemy `joinedload()` or `subqueryload()` for soldier/group relationships. |
| Large group attendance recording (>100 soldiers) | Single transaction with batch insert/update. No per-row round trips. |
| Slow login due to bcrypt cost factor | bcrypt cost factor of 12 takes ~250ms on modern hardware. Acceptable. Use 10 if performance is a concern. |

### 12.5 Deployment Readiness Checklist

- [ ] `FLASK_ENV=production` set on Render
- [ ] `SECRET_KEY` set to a strong random value (64+ characters)
- [ ] `DATABASE_URL` points to Supabase production database
- [ ] `SESSION_COOKIE_SECURE=True` (HTTPS only)
- [ ] Tailwind CSS production build purged and self-hosted
- [ ] All debug endpoints disabled
- [ ] CORS not enabled (no external APIs)
- [ ] SSL/TLS enforced at Render level
- [ ] Supabase connection pool configured (PgBouncer)
- [ ] Database migrations run against production
- [ ] Initial admin account created via seed script
- [ ] Logging configured to stdout (captured by Render)
- [ ] Application monitoring via Render dashboard

---

*End of Document*
