# Attendance Management System — REST API Specification

**Version:** 1.0  
**Status:** Final  
**Author:** Principal Backend API Architect  
**Base Protocol:** HTTPS  
**Content Type:** application/json  
**Last Updated:** 2026-07-10

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [API Conventions](#2-api-conventions)
3. [Authentication Endpoints](#3-authentication-endpoints)
4. [Dashboard Endpoints](#4-dashboard-endpoints)
5. [Group Endpoints](#5-group-endpoints)
6. [Leader Endpoints](#6-leader-endpoints)
7. [Soldier Endpoints](#7-soldier-endpoints)
8. [Attendance Endpoints](#8-attendance-endpoints)
9. [Statistics Endpoints](#9-statistics-endpoints)
10. [Audit Log Endpoints](#10-audit-log-endpoints)
11. [Authentication & Authorization Flow](#11-authentication--authorization-flow)
12. [Session Lifecycle](#12-session-lifecycle)
13. [API Review & Improvements](#13-api-review--improvements)

---

## 1. Introduction

This document defines the complete REST API specification for the Attendance Management System. The API exposes all system functionality through a consistent interface.

### Design Principles

| Principle | Application |
|---|---|
| **RESTful resource naming** | Plural nouns for collections (`/api/groups`, `/api/soldiers`), nested for relationships (`/api/soldiers/{id}/move`) |
| **Consistent response envelope** | Every response follows the same structure |
| **Session-based auth** | Uses Flask-Login sessions; no token-based auth for v1 |
| **Role-scoped data** | Leaders automatically scoped to their group via session |
| **Server-enforced authorization** | Every endpoint checks role permissions |
| **Transactional integrity** | State-changing operations are atomic |
| **Semantic HTTP methods** | GET for retrieval, POST for creation, PUT for full replacement, DELETE for removal |

### Data Types Convention

| Type | Format | Example |
|---|---|---|
| `uuid` | UUID v4 string | `"a1b2c3d4-e5f6-7890-abcd-ef1234567890"` |
| `date` | ISO 8601 date | `"2026-07-10"` |
| `datetime` | ISO 8601 datetime (UTC) | `"2026-07-10T08:30:15Z"` |
| `enum` | snake_case string | `"present"`, `"absent_justified"` |
| `email` | RFC 5321 | `"admin@example.com"` |

---

## 2. API Conventions

### 2.1 Base URL

```
Production:  https://ams.example.com/api
Development: http://localhost:5000/api
```

All endpoints are prefixed with `/api`. The API is served under the same origin as the HTML application (no CORS for v1).

### 2.2 Authentication

The API uses **session-based authentication** via HTTP-only cookies managed by Flask-Login.

| Mechanism | Detail |
|---|---|
| **Session storage** | Signed cookie (`session`), HTTP-only, Secure in production, SameSite=Lax |
| **Auth header** | Not used for v1 (no Bearer/API key support) |
| **CSRF protection** | Required for POST, PUT, DELETE. Sent as `X-CSRFToken` header. Obtained via `GET /api/auth/session`. |
| **Unauthenticated access** | Returns `401 Unauthorized` for protected endpoints |

### 2.3 Content Type & Headers

#### Request Headers

| Header | Required For | Value |
|---|---|---|
| `Content-Type` | POST, PUT, DELETE | `application/json` |
| `X-CSRFToken` | POST, PUT, DELETE (session clients) | CSRF token value |
| `X-Requested-With` | XMLHttpRequest | `XMLHttpRequest` |

#### Response Headers

| Header | Always | Purpose |
|---|---|---|
| `Content-Type` | Yes | `application/json` |
| `X-Request-Id` | Yes | Unique request tracing ID |
| `Retry-After` | 429 responses | Seconds until rate limit resets |

### 2.4 Standard Response Format

```json
{
  "success": true,
  "message": "Operation completed successfully",
  "data": {},
  "errors": null,
  "pagination": null,
  "timestamp": "2026-07-10T08:30:15Z"
}
```

| Field | Type | Always | Description |
|---|---|---|---|
| `success` | `boolean` | Yes | `true` for 2xx, `false` for 4xx/5xx |
| `message` | `string` or `null` | Yes | Human-readable status message |
| `data` | `object`, `array`, or `null` | Yes | Response payload |
| `errors` | `array` or `null` | Yes | Validation/per-item errors |
| `pagination` | `object` or `null` | Paginated endpoints | Pagination metadata |
| `timestamp` | `string` | Yes | ISO 8601 UTC timestamp of response |

### 2.5 Error Response Format

```json
{
  "success": false,
  "message": "Validation failed",
  "data": null,
  "errors": [
    {
      "field": "email",
      "message": "Email is required",
      "code": "required"
    },
    {
      "field": "password",
      "message": "Password must be at least 8 characters",
      "code": "min_length"
    }
  ],
  "timestamp": "2026-07-10T08:30:15Z"
}
```

| Error Field | Type | Always | Description |
|---|---|---|---|
| `field` | `string` or `null` | No | The input field that caused the error |
| `message` | `string` | Yes | Human-readable error description |
| `code` | `string` | No | Machine-readable error code |

#### Common Error Codes

| Code | HTTP Status | Meaning |
|---|---|---|
| `required` | 400 | Missing required field |
| `invalid_format` | 400 | Field format validation failed |
| `min_length` | 400 | Below minimum length |
| `max_length` | 400 | Exceeds maximum length |
| `not_unique` | 409 | Value violates uniqueness constraint |
| `not_found` | 404 | Resource does not exist |
| `unauthorized` | 401 | Not authenticated |
| `forbidden` | 403 | Not authorized for this action |
| `rate_limited` | 429 | Too many requests |
| `business_rule` | 409 | Business rule violation |
| `conflict` | 409 | Resource state conflict |
| `cross_field` | 400 | Cross-field validation failure |
| `past_immutable` | 422 | Cannot modify past attendance record |
| `group_mismatch` | 403 | Leader does not own this group |

### 2.6 HTTP Status Codes

| Code | Usage | Response `success` |
|---|---|---|
| `200 OK` | Successful GET, PUT, DELETE | `true` |
| `201 Created` | Successful POST (resource created) | `true` |
| `204 No Content` | Successful DELETE (no body) | N/A |
| `400 Bad Request` | Validation failure | `false` |
| `401 Unauthorized` | Not authenticated | `false` |
| `403 Forbidden` | Authenticated but insufficient permissions | `false` |
| `404 Not Found` | Resource does not exist | `false` |
| `409 Conflict` | Business rule violation, duplicate | `false` |
| `422 Unprocessable Entity` | Business rule prevents operation | `false` |
| `429 Too Many Requests` | Rate limit exceeded | `false` |
| `500 Internal Server Error` | Unexpected server error | `false` |
| `503 Service Unavailable` | Infrastructure failure | `false` |

### 2.7 Pagination

#### Request Parameters

| Parameter | Type | Default | Max | Description |
|---|---|---|---|---|
| `page` | `integer` | `1` | — | Page number (1-indexed) |
| `per_page` | `integer` | `25` | `100` | Items per page |

#### Response `pagination` Object

```json
"pagination": {
  "page": 1,
  "per_page": 25,
  "total": 87,
  "total_pages": 4,
  "next_page": 2,
  "prev_page": null,
  "first_page": 1,
  "last_page": 4
}
```

| Field | Type | Description |
|---|---|---|
| `page` | `integer` | Current page number |
| `per_page` | `integer` | Items per page |
| `total` | `integer` | Total items matching the query |
| `total_pages` | `integer` | Total pages |
| `next_page` | `integer` or `null` | Next page number |
| `prev_page` | `integer` or `null` | Previous page number |
| `first_page` | `integer` | Always 1 |
| `last_page` | `integer` | Same as `total_pages` |

### 2.8 Filtering

Filtering uses a `filter_` prefix convention:

| Pattern | Example | Description |
|---|---|---|
| `filter_{field}` | `?filter_status=present` | Exact match |
| `filter_{field}_from` | `?filter_date_from=2026-07-01` | Greater-than-or-equal for dates/numbers |
| `filter_{field}_to` | `?filter_date_to=2026-07-10` | Less-than-or-equal for dates/numbers |

### 2.9 Sorting

| Parameter | Default | Example |
|---|---|---|
| `sort_by` | `created_at` | `?sort_by=full_name` |
| `sort_order` | `desc` | `?sort_order=asc` |

### 2.10 Search

| Parameter | Behavior | Example |
|---|---|---|
| `q` | Full-text search across defined fields | `?q=John` |
| `search_{field}` | Field-specific search | `?search_military_number=12345` |

Searches are case-insensitive substring matches (v1).

---

## 3. Authentication Endpoints

### 3.1 Admin Login

| Property | Value |
|---|---|
| **Name** | Admin Login |
| **Method** | `POST` |
| **URL** | `/api/auth/admin/login` |
| **Authentication** | None |
| **Role** | Public |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `email` | `string` | Yes | Valid email format, max 255 characters |
| `password` | `string` | Yes | Min 8 characters |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "admin": {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "email": "admin@example.com",
      "full_name": "Jane Admin"
    },
    "session": {
      "created_at": "2026-07-10T08:30:15Z",
      "expires_at": "2026-07-10T16:30:15Z"
    }
  },
  "errors": null,
  "pagination": null,
  "timestamp": "2026-07-10T08:30:15Z"
}
```

Response sets `Set-Cookie` header with the session cookie.

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `400` | Missing/invalid email or password | `"Validation failed"` |
| `401` | Invalid credentials | `"Invalid email or password"` (generic) |
| `409` | Account deactivated | `"Account is not available"` (generic) |
| `429` | Rate limited (5 failures in 15 min) | `"Too many attempts. Try again in 15 minutes."` |

**Headers on 429:** `Retry-After: 900`

#### Rate Limiting

- 5 failed attempts within a rolling 15-minute window triggers a 15-minute lockout
- Identifier: email address. Counter resets after successful login.

#### Authorization Rules

- No authentication required (public endpoint)

---

### 3.2 Admin Logout

| Property | Value |
|---|---|
| **Name** | Admin Logout |
| **Method** | `POST` |
| **URL** | `/api/auth/admin/logout` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Request Body

None.

#### Success Response — `200 OK`

```json
{
  "success": true,
  "message": "Logged out successfully",
  "data": null,
  "errors": null,
  "pagination": null,
  "timestamp": "2026-07-10T16:30:00Z"
}
```

Response clears the session cookie.

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `401` | Not authenticated | `"Authentication required"` |

#### Authorization Rules

- Must be authenticated as `admin`. Leader receives `403`.

---

### 3.3 Leader Login

| Property | Value |
|---|---|
| **Name** | Leader Login |
| **Method** | `POST` |
| **URL** | `/api/auth/leader/login` |
| **Authentication** | None |
| **Role** | Public |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `pin` | `string` | Yes | Exactly 4 numeric digits. Accept `0000`. |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "leader": {
      "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
      "full_name": "John Leader",
      "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
      "group_name": "Alpha Company"
    },
    "session": {
      "created_at": "2026-07-10T08:30:15Z",
      "expires_at": "2026-07-10T16:30:15Z"
    }
  },
  "errors": null,
  "pagination": null,
  "timestamp": "2026-07-10T08:30:15Z"
}
```

**Critical:** `pin_hash` is **never** returned in any response.

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `400` | PIN not 4 digits | `"Validation failed"` |
| `401` | Invalid PIN | `"Invalid PIN"` (generic) |
| `429` | Account locked (5 failures) | `"Account is not available. Try again later."` (generic) |

**Headers on 429:** `Retry-After: 900`

#### Rate Limiting

- 5 failed attempts within 15 minutes locks the account for 15 minutes
- Lockout tracked in `leaders.locked_until` column

#### Authorization Rules

- No authentication required (public endpoint)

---

### 3.4 Leader Logout

| Property | Value |
|---|---|
| **Name** | Leader Logout |
| **Method** | `POST` |
| **URL** | `/api/auth/leader/logout` |
| **Authentication** | Required |
| **Role** | `leader` |

#### Request Body

None.

#### Success Response — `200 OK`

```json
{
  "success": true,
  "message": "Logged out successfully",
  "data": null,
  "errors": null,
  "pagination": null,
  "timestamp": "2026-07-10T16:30:00Z"
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `401` | Not authenticated | `"Authentication required"` |

#### Authorization Rules

- Must be authenticated as `leader`. Admin receives `403`.

---

### 3.5 Session Check

| Property | Value |
|---|---|
| **Name** | Session Check |
| **Method** | `GET` |
| **URL** | `/api/auth/session` |
| **Authentication** | Not required |
| **Role** | Public |

#### Success Response (Authenticated Admin) — `200 OK`

```json
{
  "success": true,
  "message": null,
  "data": {
    "authenticated": true,
    "role": "admin",
    "csrf_token": "IjFhMjNiM2Q0LWU1ZjYtNzg5MC1hYmNkLWVmMTIzNDU2Nzg5MCI...",
    "user": {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "full_name": "Jane Admin",
      "email": "admin@example.com"
    },
    "session": {
      "created_at": "2026-07-10T08:30:15Z",
      "expires_at": "2026-07-10T16:30:15Z",
      "idle_timeout_remaining_seconds": 1200
    }
  },
  "errors": null,
  "pagination": null,
  "timestamp": "2026-07-10T12:30:15Z"
}
```

#### Success Response (Leader) — `200 OK`

```json
{
  "success": true,
  "data": {
    "authenticated": true,
    "role": "leader",
    "csrf_token": "...",
    "user": {
      "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
      "full_name": "John Leader",
      "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
      "group_name": "Alpha Company"
    },
    "session": {
      "created_at": "2026-07-10T08:30:15Z",
      "expires_at": "2026-07-10T16:30:15Z",
      "idle_timeout_remaining_seconds": 1200
    }
  }
}
```

#### Success Response (Unauthenticated) — `200 OK`

```json
{
  "success": true,
  "data": {
    "authenticated": false,
    "role": null,
    "csrf_token": null,
    "user": null,
    "session": null
  }
}
```

#### Authorization Rules

- Public endpoint. Returns different data based on authentication state.

---

## 4. Dashboard Endpoints

### 4.1 Administrator Dashboard

| Property | Value |
|---|---|
| **Name** | Admin Dashboard |
| **Method** | `GET` |
| **URL** | `/api/dashboard/admin` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `date` | `date` | No | Today (server) | Dashboard date |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "message": null,
  "data": {
    "total_soldiers": 150,
    "total_groups": 8,
    "total_leaders": 7,
    "today": {
      "date": "2026-07-10",
      "present": 120,
      "absent_justified": 5,
      "absent_unjustified": 3,
      "total_recorded": 128,
      "total_soldiers": 150,
      "completion_percentage": 85.33
    },
    "groups": {
      "completed": 5,
      "pending": 3,
      "total": 8,
      "detail": [
        {
          "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
          "group_name": "Alpha Company",
          "total_soldiers": 25,
          "recorded": 25,
          "remaining": 0,
          "status": "completed"
        },
        {
          "group_id": "d4e5f6a7-b8c9-0123-defa-234567890123",
          "group_name": "Bravo Team",
          "total_soldiers": 20,
          "recorded": 15,
          "remaining": 5,
          "status": "pending"
        }
      ]
    }
  },
  "errors": null,
  "pagination": null,
  "timestamp": "2026-07-10T08:30:15Z"
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `401` | Not authenticated | `"Authentication required"` |
| `403` | Not an admin | `"Admin access required"` |

#### Authorization Rules

- `admin` role required

---

### 4.2 Leader Dashboard

| Property | Value |
|---|---|
| **Name** | Leader Dashboard |
| **Method** | `GET` |
| **URL** | `/api/dashboard/leader` |
| **Authentication** | Required |
| **Role** | `leader` |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "data": {
    "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
    "group_name": "Alpha Company",
    "total_soldiers": 20,
    "recorded_soldiers": 15,
    "remaining_soldiers": 5,
    "completion_percentage": 75.0,
    "today_summary": {
      "present": 12,
      "absent_justified": 2,
      "absent_unjustified": 1,
      "unrecorded": 5
    },
    "soldiers": [
      {
        "soldier_id": "e5f6a7b8-c9d0-1234-efab-345678901234",
        "military_number": "12345",
        "full_name": "John Doe",
        "status": "present",
        "justification_reason": null,
        "recorded": true
      },
      {
        "soldier_id": "f6a7b8c9-d0e1-2345-fabc-456789012345",
        "military_number": "12346",
        "full_name": "Jane Doe",
        "status": null,
        "justification_reason": null,
        "recorded": false
      }
    ]
  }
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `401` | Not authenticated | `"Authentication required"` |
| `403` | Not a leader | `"Leader access required"` |

#### Authorization Rules

- `leader` role required. Data scoped to session's `group_id`.

---

## 5. Group Endpoints

### 5.1 List Groups

| Property | Value |
|---|---|
| **Name** | List Groups |
| **Method** | `GET` |
| **URL** | `/api/groups` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `page` | `integer` | Page number (default: 1) |
| `per_page` | `integer` | Items per page (default: 25, max: 100) |
| `sort_by` | `string` | `name`, `created_at`, `soldier_count` (default: `created_at`) |
| `sort_order` | `string` | `asc` or `desc` (default: `desc`) |
| `q` | `string` | Search by group name |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "data": [
    {
      "id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
      "name": "Alpha Company",
      "description": "Front line reconnaissance unit",
      "soldier_count": 25,
      "leader": {
        "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
        "full_name": "John Leader"
      },
      "has_leader": true,
      "created_at": "2026-07-01T08:00:00Z",
      "updated_at": "2026-07-10T08:00:00Z"
    }
  ],
  "pagination": {
    "page": 1, "per_page": 25, "total": 8, "total_pages": 1,
    "next_page": null, "prev_page": null, "first_page": 1, "last_page": 1
  }
}
```

#### Authorization Rules

- `admin` role required. Returns only non-deleted groups.

---

### 5.2 Create Group

| Property | Value |
|---|---|
| **Name** | Create Group |
| **Method** | `POST` |
| **URL** | `/api/groups` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `name` | `string` | Yes | Max 100 chars, unique, pattern `^[a-zA-Z0-9 _-]+$` |
| `description` | `string` | No | Max 1000 chars |

#### Success Response — `201 Created`

```json
{
  "success": true,
  "message": "Group created successfully",
  "data": {
    "id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
    "name": "Alpha Company",
    "description": null,
    "soldier_count": 0,
    "leader": null,
    "has_leader": false,
    "created_at": "2026-07-10T08:30:15Z",
    "updated_at": "2026-07-10T08:30:15Z"
  }
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `400` | Validation failure | `"Validation failed"` |
| `401` | Not authenticated | `"Authentication required"` |
| `403` | Not an admin | `"Admin access required"` |
| `409` | Duplicate group name | `"A group with this name already exists"` |

#### Audit Logging

Creates audit entry: `entity_type: "group"`, `action_type: "created"`

---

### 5.3 Get Group

| Property | Value |
|---|---|
| **Name** | Get Group |
| **Method** | `GET` |
| **URL** | `/api/groups/{id}` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Path Parameters: `id` (uuid) — Group ID.

Success returns the group object (same structure as list item). Returns `404` if not found or deleted.

---

### 5.4 Update Group

| Property | Value |
|---|---|
| **Name** | Update Group |
| **Method** | `PUT` |
| **URL** | `/api/groups/{id}` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `name` | `string` | Yes | Max 100 chars, unique (excluding self) |
| `description` | `string` | No | Max 1000 chars |

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `400` | Validation failure | `"Validation failed"` |
| `401` | Not authenticated | `"Authentication required"` |
| `403` | Not an admin | `"Admin access required"` |
| `404` | Group not found | `"Group not found"` |
| `409` | Duplicate name | `"A group with this name already exists"` |

#### Audit Logging

Creates audit entry: `entity_type: "group"`, `action_type: "edited"`

---

### 5.5 Delete Group

| Property | Value |
|---|---|
| **Name** | Delete Group |
| **Method** | `DELETE` |
| **URL** | `/api/groups/{id}` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Path Parameters: `id` (uuid) — Group ID.

#### Success Response — `200 OK`

```json
{
  "success": true,
  "message": "Group deleted successfully",
  "data": null
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `401` | Not authenticated | `"Authentication required"` |
| `403` | Not an admin | `"Admin access required"` |
| `404` | Group not found | `"Group not found"` |
| `409` | Group has assigned soldiers | `"Cannot delete group — 5 soldier(s) are still assigned."` |
| `409` | Group has assigned leader | `"Cannot delete group — a leader is assigned. Remove the leader first."` |

#### Business Rules

- BR6 enforced: group must have zero assigned soldiers
- Leader must be reassigned or removed first
- Group is soft-deleted (`deleted_at = NOW()`)
- Historical attendance records preserve `group_id_snapshot`

#### Audit Logging

Creates audit entry: `entity_type: "group"`, `action_type: "deleted"`

---

### 5.6 List Available Groups (No Leader)

| Property | Value |
|---|---|
| **Name** | List Available Groups |
| **Method** | `GET` |
| **URL** | `/api/groups/available` |
| **Authentication** | Required |
| **Role** | `admin` |

Returns active groups without a leader. Includes `id`, `name`, `soldier_count`.

---

## 6. Leader Endpoints

### 6.1 List Leaders

| Property | Value |
|---|---|
| **Name** | List Leaders |
| **Method** | `GET` |
| **URL** | `/api/leaders` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `page` | `integer` | Page number (default: 1) |
| `per_page` | `integer` | Items per page (default: 25, max: 100) |
| `sort_by` | `string` | `full_name`, `created_at`, `group_name` (default: `created_at`) |
| `sort_order` | `string` | `asc` or `desc` (default: `desc`) |
| `q` | `string` | Search by `full_name` |
| `filter_is_active` | `boolean` | Filter by active status |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "data": [
    {
      "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
      "full_name": "John Leader",
      "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
      "group_name": "Alpha Company",
      "is_active": true,
      "last_login_at": "2026-07-10T08:00:00Z",
      "created_at": "2026-07-01T08:00:00Z",
      "updated_at": "2026-07-10T08:00:00Z"
    }
  ],
  "pagination": {
    "page": 1, "per_page": 25, "total": 7, "total_pages": 1,
    "next_page": null, "prev_page": null, "first_page": 1, "last_page": 1
  }
}
```

**Critical:** `pin_hash`, `failed_login_attempts`, `locked_until` are **never** returned.

---

### 6.2 Create Leader

| Property | Value |
|---|---|
| **Name** | Create Leader |
| **Method** | `POST` |
| **URL** | `/api/leaders` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `full_name` | `string` | Yes | Max 100 chars |
| `group_id` | `uuid` | Yes | Must reference existing group without a leader |
| `pin` | `string` | Yes | Exactly 4 digits (`^[0-9]{4}$`) |
| `confirm_pin` | `string` | Yes | Must match `pin` |

#### Success Response — `201 Created`

```json
{
  "success": true,
  "message": "Leader created successfully",
  "data": {
    "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
    "full_name": "John Leader",
    "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
    "group_name": "Alpha Company",
    "is_active": true,
    "created_at": "2026-07-10T08:30:15Z",
    "updated_at": "2026-07-10T08:30:15Z"
  }
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `400` | Validation failure | `"Validation failed"` |
| `401` | Not authenticated | `"Authentication required"` |
| `403` | Not an admin | `"Admin access required"` |
| `404` | Group not found | `"Group not found"` |
| `409` | Group already has a leader | `"This group already has a leader assigned"` |
| `409` | PIN confirmation mismatch | `"PIN confirmation does not match"` |

#### Business Rules

- BR7 enforced: UNIQUE constraint on `leaders.group_id`
- PIN is bcrypt-hashed before storage

#### Audit Logging

Creates audit entry: `entity_type: "leader"`, `action_type: "created"`

---

### 6.3 Get Leader

| Property | Value |
|---|---|
| **Method** | `GET` |
| **URL** | `/api/leaders/{id}` |
| **Role** | `admin` |

Returns a single leader (same structure as list item). Returns `404` if not found.

---

### 6.4 Update Leader

| Property | Value |
|---|---|
| **Method** | `PUT` |
| **URL** | `/api/leaders/{id}` |
| **Role** | `admin` |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `full_name` | `string` | Yes | Max 100 chars |
| `group_id` | `uuid` | Yes | Must reference existing group. Must be unique (no other leader assigned to that group) unless updating own record. |

#### Audit Logging

Creates audit entry: `entity_type: "leader"`, `action_type: "edited"`

---

### 6.5 Delete Leader

| Property | Value |
|---|---|
| **Method** | `DELETE` |
| **URL** | `/api/leaders/{id}` |
| **Role** | `admin` |

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `409` | Leader has attendance records | `"Cannot delete leader — they have recorded attendance. Deactivate instead."` |

#### Business Rules

- Leader with attendance records cannot be deleted (FK `ON DELETE RESTRICT`)
- Leaders are hard-deleted

#### Audit Logging

Creates audit entry: `entity_type: "leader"`, `action_type: "deleted"`

---

### 6.6 Reset Leader PIN

| Property | Value |
|---|---|
| **Name** | Reset Leader PIN |
| **Method** | `POST` |
| **URL** | `/api/leaders/{id}/reset-pin` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `new_pin` | `string` | Yes | Exactly 4 numeric digits |
| `confirm_pin` | `string` | Yes | Must match `new_pin` |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "message": "PIN reset successfully",
  "data": {
    "leader_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
    "leader_name": "John Leader"
  }
}
```

#### Security Notes

- PIN is bcrypt-hashed before storage. Old PIN is irreversibly replaced.
- `failed_login_attempts` is reset to 0. `locked_until` is cleared.
- PIN is **never** returned in the response.

#### Audit Logging

Creates audit entry: `entity_type: "leader"`, `action_type: "pin_changed"`. **Never log the PIN value.**

---

## 7. Soldier Endpoints

### 7.1 List Soldiers

| Property | Value |
|---|---|
| **Name** | List Soldiers |
| **Method** | `GET` |
| **URL** | `/api/soldiers` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `page` | `integer` | Page number (default: 1) |
| `per_page` | `integer` | Items per page (default: 25, max: 100) |
| `sort_by` | `string` | `military_number`, `full_name`, `battalion`, `company`, `group_name`, `created_at` (default: `full_name`) |
| `sort_order` | `string` | `asc` or `desc` (default: `asc`) |
| `q` | `string` | Search across `military_number` and `full_name` |
| `filter_group_id` | `uuid` | Filter by assigned group |
| `filter_company` | `string` | Filter by company |
| `filter_battalion` | `string` | Filter by battalion |
| `include_deleted` | `boolean` | Include soft-deleted soldiers (default: `false`) |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "data": [
    {
      "id": "e5f6a7b8-c9d0-1234-efab-345678901234",
      "military_number": "12345",
      "full_name": "John Doe",
      "battalion": "1st Battalion",
      "company": "Alpha Company",
      "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
      "group_name": "Alpha Company",
      "created_at": "2026-07-01T08:00:00Z",
      "updated_at": "2026-07-10T08:00:00Z"
    }
  ],
  "pagination": {
    "page": 1, "per_page": 25, "total": 150, "total_pages": 6,
    "next_page": 2, "prev_page": null, "first_page": 1, "last_page": 6
  }
}
```

Returns only non-deleted soldiers by default.

---

### 7.2 Create Soldier

| Property | Value |
|---|---|
| **Method** | `POST` |
| **URL** | `/api/soldiers` |
| **Role** | `admin` |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `military_number` | `string` | Yes | Max 50 chars. Unique across ALL soldiers (including deleted). |
| `full_name` | `string` | Yes | Max 200 chars |
| `battalion` | `string` | Yes | Max 100 chars |
| `company` | `string` | Yes | Max 100 chars |
| `group_id` | `uuid` | Yes | Must reference an existing active group |

#### Success Response — `201 Created`

```json
{
  "success": true,
  "message": "Soldier created successfully",
  "data": {
    "id": "e5f6a7b8-c9d0-1234-efab-345678901234",
    "military_number": "12345",
    "full_name": "John Doe",
    "battalion": "1st Battalion",
    "company": "Alpha Company",
    "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
    "group_name": "Alpha Company",
    "created_at": "2026-07-10T08:30:15Z",
    "updated_at": "2026-07-10T08:30:15Z"
  }
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `409` | Duplicate military number | `"This Military Number is already in use"` (BR8) |

#### Audit Logging

Creates audit entry: `entity_type: "soldier"`, `action_type: "added"`

---

### 7.3 Get Soldier

| Property | Value |
|---|---|
| **Method** | `GET` |
| **URL** | `/api/soldiers/{id}` |
| **Role** | `admin` |

Returns a single soldier. `404` if not found.

---

### 7.4 Update Soldier

| Property | Value |
|---|---|
| **Method** | `PUT` |
| **URL** | `/api/soldiers/{id}` |
| **Role** | `admin` |

#### Request Body: same fields as Create Soldier.

#### Audit Logging

Creates audit entry: `entity_type: "soldier"`, `action_type: "edited"`

---

### 7.5 Delete Soldier

| Property | Value |
|---|---|
| **Method** | `DELETE` |
| **URL** | `/api/soldiers/{id}` |
| **Role** | `admin` |

Soft-deletes the soldier (`deleted_at = NOW()`). Attendance history is preserved.

#### Audit Logging

Creates audit entry: `entity_type: "soldier"`, `action_type: "deleted"`

---

### 7.6 Move Soldier Between Groups

| Property | Value |
|---|---|
| **Name** | Move Soldier |
| **Method** | `POST` |
| **URL** | `/api/soldiers/{id}/move` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Request Body

| Field | Type | Required | Validation |
|---|---|---|---|
| `new_group_id` | `uuid` | Yes | Must reference an existing active group. Must differ from current group. |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "message": "Soldier moved successfully",
  "data": {
    "soldier_id": "e5f6a7b8-c9d0-1234-efab-345678901234",
    "military_number": "12345",
    "full_name": "John Doe",
    "previous_group": {
      "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
      "group_name": "Alpha Company"
    },
    "new_group": {
      "group_id": "d4e5f6a7-b8c9-0123-defa-234567890123",
      "group_name": "Bravo Team"
    },
    "attendance_affected": false,
    "note": "Today's attendance records remain under the previous group. New group applies from tomorrow."
  }
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `400` | Same group | `"Soldier is already assigned to this group"` |

#### Business Rules

- BR4 enforced: today's attendance remains under the original group's snapshot
- New group applies starting the next attendance day

#### Audit Logging

Creates audit entry: `entity_type: "soldier"`, `action_type: "group_changed"`

---

## 8. Attendance Endpoints

### 8.1 Get Today's Attendance

| Property | Value |
|---|---|
| **Name** | Get Today's Attendance |
| **Method** | `GET` |
| **URL** | `/api/attendance/today` |
| **Authentication** | Required |
| **Role** | `admin` or `leader` |

#### Query Parameters

| Parameter | Type | Role | Description |
|---|---|---|---|
| `group_id` | `uuid` | admin only | Filter by group. Ignored for leaders. |

#### Role Behavior

| Role | Scoping |
|---|---|
| `admin` | Returns attendance for all groups. Can filter via `?group_id=`. |
| `leader` | Returns attendance only for own group (from session). |

#### Success Response (Admin) — `200 OK`

```json
{
  "success": true,
  "data": {
    "date": "2026-07-10",
    "groups": [
      {
        "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
        "group_name": "Alpha Company",
        "soldiers": [
          {
            "soldier_id": "e5f6a7b8-c9d0-1234-efab-345678901234",
            "military_number": "12345",
            "full_name": "John Doe",
            "status": "present",
            "justification_reason": null,
            "recorded_by": "John Leader",
            "recorded_at": "2026-07-10T08:00:00Z"
          },
          {
            "soldier_id": "f6a7b8c9-d0e1-2345-fabc-456789012345",
            "military_number": "12346",
            "full_name": "Jane Doe",
            "status": null,
            "justification_reason": null,
            "recorded_by": null,
            "recorded_at": null
          }
        ],
        "summary": {
          "total": 20, "recorded": 15, "present": 12,
          "absent_justified": 2, "absent_unjustified": 1, "unrecorded": 5
        }
      }
    ],
    "overall_summary": {
      "total_soldiers": 150, "total_recorded": 128,
      "total_present": 120, "total_absent_justified": 5,
      "total_absent_unjustified": 3, "completion_percentage": 85.33
    }
  }
}
```

#### Success Response (Leader) — `200 OK`

Flatter structure (no nested groups array). Includes `group_id`, `group_name`, `soldiers[]`, `summary`.

---

### 8.2 Update Today's Attendance (Bulk)

| Property | Value |
|---|---|
| **Name** | Update Today's Attendance |
| **Method** | `PUT` |
| **URL** | `/api/attendance/today` |
| **Authentication** | Required |
| **Role** | `leader` |

#### Request Body

| Field | Type | Required | Description |
|---|---|---|---|
| `records` | `array` | Yes | Array of attendance record objects (max 200) |

#### Record Object

| Field | Type | Required | Validation |
|---|---|---|---|
| `soldier_id` | `uuid` | Yes | Must belong to leader's group |
| `status` | `string` | Yes | One of: `present`, `absent_unjustified`, `absent_justified` |
| `justification_reason` | `string` or `null` | Conditional | Required if `absent_justified` (10–500 chars). Must be `null` otherwise. |

#### Validation Rules

- Attendance date is server `CURRENT_DATE` — enforced server-side (EC5, SR15)
- All soldiers must belong to leader's group

#### Success Response — `200 OK`

Supports **partial success**:

```json
{
  "success": true,
  "message": "Attendance updated successfully",
  "data": {
    "date": "2026-07-10",
    "updated": 18,
    "errors": [
      {
        "soldier_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "status": "absent_justified",
        "justification_reason": "",
        "field_errors": {
          "justification_reason": ["Reason is required when status is Absent (Justified)"]
        }
      }
    ]
  }
}
```

#### Error Responses

| Status | Condition | Message |
|---|---|---|
| `400` | All records failed validation | `"Validation failed"` |
| `400` | Date has changed (crosses midnight) | `"Attendance can only be recorded for the current day."` (EC1, EC5) |
| `400` | Future date detected | `"Attendance cannot be recorded for a future date."` (EC14) |
| `403` | Soldier not in leader's group | Per-item error with `group_mismatch` code |
| `422` | Past date modification attempt | `"Attendance records for past dates cannot be modified."` |

#### Business Rules

- BR1: One session per soldier per day (upsert pattern)
- BR2: Only editable during current calendar day
- BR5: Justification required with `absent_justified`
- Transactional: all-or-nothing at the database level (EC12)
- Leader's `group_id` derived from session (EC3)

#### Authorization Rules

- `leader` role required. Admin cannot call this endpoint.

---

### 8.3 Get Attendance History

| Property | Value |
|---|---|
| **Name** | Get Attendance History |
| **Method** | `GET` |
| **URL** | `/api/attendance/history` |
| **Authentication** | Required |
| **Role** | `admin` or `leader` |

#### Query Parameters

| Parameter | Type | Role | Description |
|---|---|---|---|
| `page` | `integer` | Both | Page number (default: 1) |
| `per_page` | `integer` | Both | Items per page (default: 25, max: 100) |
| `sort_by` | `string` | Both | `attendance_date`, `soldier_name`, `status`, `group_name` (default: `attendance_date`) |
| `sort_order` | `string` | Both | `asc` or `desc` (default: `desc`) |
| `filter_date_from` | `date` | Both | Start date (inclusive) |
| `filter_date_to` | `date` | Both | End date (inclusive) |
| `filter_group_id` | `uuid` | admin only | Filter by group |
| `filter_soldier_id` | `uuid` | Both | Filter by soldier |
| `filter_status` | `string` | Both | Filter by status |

#### Role Behavior

- `admin`: full access. `leader`: scoped to own group.

#### Success Response — `200 OK`

```json
{
  "success": true,
  "data": [
    {
      "attendance_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
      "attendance_date": "2026-07-10",
      "soldier": {
        "id": "e5f6a7b8-c9d0-1234-efab-345678901234",
        "military_number": "12345",
        "full_name": "John Doe",
        "deleted": false
      },
      "status": "present",
      "justification_reason": null,
      "group_snapshot": {
        "group_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
        "group_name": "Alpha Company"
      },
      "recorded_by": {
        "leader_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
        "leader_name": "John Leader"
      },
      "created_at": "2026-07-10T08:00:00Z",
      "updated_at": "2026-07-10T08:00:00Z"
    }
  ],
  "pagination": {
    "page": 1, "per_page": 25, "total": 450, "total_pages": 18,
    "next_page": 2, "prev_page": null, "first_page": 1, "last_page": 18
  }
}
```

---

### 8.4 Get Daily Summary

| Property | Value |
|---|---|
| **Method** | `GET` |
| **URL** | `/api/attendance/summary/daily` |
| **Role** | `admin` |

#### Query Parameters: `date` (date, optional, defaults to today).

Returns per-date and per-group aggregated counts.

---

### 8.5 Get Group Summary

| Property | Value |
|---|---|
| **Method** | `GET` |
| **URL** | `/api/attendance/summary/group/{group_id}` |
| **Role** | `admin` |

#### Query Parameters: `date_from` (default 30 days ago), `date_to` (default today).

Returns per-day attendance breakdown for the group.

---

## 9. Statistics Endpoints

### 9.1 Today's Statistics

| Property | Value |
|---|---|
| **Name** | Today's Statistics |
| **Method** | `GET` |
| **URL** | `/api/statistics/today` |
| **Authentication** | Required |
| **Role** | `admin` |

Returns granular per-group breakdown for today: `overview`, `attendance_breakdown` (with percentages), `by_group` array.

---

### 9.2 Historical Statistics

| Property | Value |
|---|---|
| **Name** | Historical Statistics |
| **Method** | `GET` |
| **URL** | `/api/statistics/historical` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `date_from` | `date` | No | 30 days ago | Start date |
| `date_to` | `date` | No | Today | End date |
| `group_id` | `uuid` | No | All groups | Filter by group |

Returns `overview` (totals + percentages), `daily` array. Max date range: 365 days.

---

### 9.3 Attendance Percentages

| Property | Value |
|---|---|
| **Name** | Attendance Percentages |
| **Method** | `GET` |
| **URL** | `/api/statistics/percentages` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `date_from` | `date` | No | 30 days ago | Start date |
| `date_to` | `date` | No | Today | End date |
| `group_by` | `string` | No | `month` | `day`, `month`, or `group` |

Returns `overall` percentages and breakdown by the selected `group_by` dimension.

---

## 10. Audit Log Endpoints

### 10.1 List Audit Logs

| Property | Value |
|---|---|
| **Name** | List Audit Logs |
| **Method** | `GET` |
| **URL** | `/api/audit-logs` |
| **Authentication** | Required |
| **Role** | `admin` |

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `page` | `integer` | Page number (default: 1) |
| `per_page` | `integer` | Items per page (default: 25, max: 100) |
| `sort_by` | `string` | `created_at`, `action_type`, `entity_type` (default: `created_at`) |
| `sort_order` | `string` | `asc` or `desc` (default: `desc`) |
| `filter_action_type` | `string` | `created`, `edited`, `deleted`, `group_changed`, `pin_changed` |
| `filter_entity_type` | `string` | `soldier`, `group`, `leader` |
| `filter_administrator_id` | `uuid` | Filter by administrator |
| `filter_date_from` | `date` | Start date |
| `filter_date_to` | `date` | End date |
| `q` | `string` | Search in `details` JSONB |

#### Success Response — `200 OK`

```json
{
  "success": true,
  "data": [
    {
      "id": "f6a7b8c9-d0e1-2345-fabc-456789012345",
      "administrator": {
        "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "full_name": "Jane Admin"
      },
      "action_type": "created",
      "entity_type": "soldier",
      "entity_id": "e5f6a7b8-c9d0-1234-efab-345678901234",
      "details": {
        "military_number": "12345",
        "full_name": "John Doe",
        "group_name": "Alpha Company",
        "admin_name": "Jane Admin"
      },
      "ip_address": "192.168.1.100",
      "created_at": "2026-07-10T08:30:15Z"
    }
  ],
  "pagination": {
    "page": 1, "per_page": 25, "total": 42, "total_pages": 2,
    "next_page": 2, "prev_page": null, "first_page": 1, "last_page": 2
  }
}
```

---

### 10.2 Get Audit Log Entry

| Property | Value |
|---|---|
| **Method** | `GET` |
| **URL** | `/api/audit-logs/{id}` |
| **Role** | `admin` |

Returns a single audit log entry. `404` if not found. Audit logs are immutable (SR13, IR12).

---

## 11. Authentication & Authorization Flow

### 11.1 Authentication States

| State | Session Cookie | `authenticated` | Access |
|---|---|---|---|
| Pre-login | None | `false` | Public endpoints only |
| Admin session | Valid `session` cookie | `true`, `role: "admin"` | All admin + shared endpoints |
| Leader session | Valid `session` cookie | `true`, `role: "leader"` | Leader-scoped endpoints |
| Expired | Expired cookie | `false` | Public endpoints only |

### 11.2 Authorization Enforcement Points

Authorization is enforced at **three layers**:

| Layer | Enforcement | Mechanism |
|---|---|---|
| **Middleware** | Authentication + Role check | `@admin_required`, `@leader_required` decorators |
| **Controller** | Group scoping | `@group_access_required` validates session group matches resource |
| **Service** | Business rules | Services reject cross-group, admin-only operations |

### 11.3 Authorization Decision Matrix

```
ENDPOINT                           admin    leader   anonymous
---------------------------------- -------- -------- ----------
POST   /api/auth/admin/login       --       --       ALLOW
POST   /api/auth/leader/login      --       --       ALLOW
GET    /api/auth/session            ALLOW    ALLOW    ALLOW
POST   /api/auth/admin/logout       ALLOW    DENY     DENY
POST   /api/auth/leader/logout      DENY     ALLOW    DENY
GET    /api/dashboard/admin         ALLOW    DENY     DENY
GET    /api/dashboard/leader        DENY     ALLOW    DENY
GET    /api/groups                  ALLOW    DENY     DENY
POST   /api/groups                  ALLOW    DENY     DENY
GET    /api/groups/{id}             ALLOW    DENY     DENY
PUT    /api/groups/{id}             ALLOW    DENY     DENY
DELETE /api/groups/{id}             ALLOW    DENY     DENY
GET    /api/groups/available        ALLOW    DENY     DENY
GET    /api/leaders                 ALLOW    DENY     DENY
POST   /api/leaders                 ALLOW    DENY     DENY
GET    /api/leaders/{id}            ALLOW    DENY     DENY
PUT    /api/leaders/{id}            ALLOW    DENY     DENY
DELETE /api/leaders/{id}            ALLOW    DENY     DENY
POST   /api/leaders/{id}/reset-pin ALLOW    DENY     DENY
GET    /api/soldiers                ALLOW    DENY     DENY
POST   /api/soldiers                ALLOW    DENY     DENY
GET    /api/soldiers/{id}           ALLOW    DENY     DENY
PUT    /api/soldiers/{id}           ALLOW    DENY     DENY
DELETE /api/soldiers/{id}           ALLOW    DENY     DENY
POST   /api/soldiers/{id}/move      ALLOW    DENY     DENY
GET    /api/attendance/today        ALLOW    ALLOW*   DENY
PUT    /api/attendance/today        DENY     ALLOW    DENY
GET    /api/attendance/history      ALLOW    ALLOW*   DENY
GET    /api/attendance/summary/daily ALLOW   DENY     DENY
GET    /api/attendance/summary/group/{id} ALLOW DENY   DENY
GET    /api/statistics/today        ALLOW    DENY     DENY
GET    /api/statistics/historical   ALLOW    DENY     DENY
GET    /api/statistics/percentages  ALLOW    DENY     DENY
GET    /api/audit-logs              ALLOW    DENY     DENY
GET    /api/audit-logs/{id}         ALLOW    DENY     DENY

* Leader access scoped to session's group_id.
```

### 11.4 Group Scoping for Leaders

Every leader-scoped endpoint enforces that the leader's group (from session) matches the data being accessed:

- `GET /api/attendance/today` → auto-filters `WHERE group_id = session.group_id`
- `PUT /api/attendance/today` → validates all `soldier_id`s belong to `session.group_id`
- `GET /api/attendance/history` → auto-filters by `session.group_id`
- `GET /api/dashboard/leader` → uses `session.group_id`

Any attempt to specify a different `group_id` is ignored (GET) or rejected with `403` (state-changing).

---

## 12. Session Lifecycle

### 12.1 Session Creation

| Event | Trigger | Session Created |
|---|---|---|
| Admin login | `POST /api/auth/admin/login` (success) | Yes |
| Leader login | `POST /api/auth/leader/login` (success) | Yes |

**Session data stored in cookie:**

Admin:
```json
{ "_user_id": "uuid", "_fresh": true, "_id": "session-id-hash", "role": "admin", "group_id": null, "created_at": 1720543200 }
```

Leader:
```json
{ "_user_id": "uuid", "_fresh": true, "_id": "session-id-hash", "role": "leader", "group_id": "uuid-of-group", "created_at": 1720543200 }
```

### 12.2 Session Validation (Every Request)

1. Extract session cookie from request
2. Decrypt and verify HMAC signature
3. Check absolute expiry (8 hours from `created_at`) → if expired, return `401`
4. Check idle timeout (30 min from last activity) → if exceeded, return `401`
5. Load user from database via `user_loader`
6. Inject user and role into request context
7. Proceed to route authorization decorators

### 12.3 Session Duration

| Parameter | Value | Configuration |
|---|---|---|
| Absolute lifetime | 8 hours | `PERMANENT_SESSION_LIFETIME` |
| Idle timeout | 30 minutes | Application-level tracking |
| Sliding expiration | No (v1) | Not implemented |

### 12.4 Session Invalidation

| Trigger | Mechanism |
|---|---|
| Logout | `logout_user()`, cookie cleared via `Set-Cookie: session=; Max-Age=0` |
| Absolute expiry | Middleware check, cookie cleared, redirect to login |
| Idle timeout | Middleware check, cookie cleared |
| Browser close | Session cookie (not persistent), deleted by browser |

### 12.5 Security Measures

| Measure | Implementation |
|---|---|
| Cookie HttpOnly | `true` — not accessible via JavaScript |
| Cookie Secure | `true` in production — HTTPS only |
| Cookie SameSite | `Lax` — prevents CSRF from external sites |
| CSRF tokens | Required for all POST, PUT, DELETE |
| Session signing | HMAC-SHA256 using `SECRET_KEY` |
| Rate limiting | 5 failures / 15 min (both roles) |
| PIN/password exposure | Never stored in session |

---

## 13. API Review & Improvements

### 13.1 Design Review Findings

| # | Finding | Severity | Resolution |
|---|---|---|---|
| R1 | Leader session stores `group_id` — stale if leader is reassigned mid-session | Medium | Validate `session.group_id` against database `leaders.group_id` on every leader-scoped request |
| R2 | No dedicated endpoint for soldier dropdown (all active groups) | Low | `GET /api/groups` serves this purpose; no additional endpoint needed |
| R3 | Attendance bulk update returns partial success — no rollback option | Medium | Intentional for UX; frontend re-submits only failed records |
| R4 | No single attendance record retrieval endpoint | Low | History endpoint provides filtering by `soldier_id` and `date` |
| R5 | Admin `GET /api/attendance/today` potentially large payload | Medium | ~50KB with 500 soldiers across 8 groups; acceptable for v1 |
| R6 | Statistics overlap with dashboard | Low | Dashboard = real-time operational; Statistics = analytical trend |
| R7 | No "deleted soldier" flag in attendance history | Low | Added `soldier.deleted: true/false` to history response |
| R8 | CSRF token requires two round trips on page load | Low | Token embedded in HTML for server-rendered pages |

### 13.2 Applied Improvements

| Improvement | Change | Rationale |
|---|---|---|
| Database-backed group validation | Leader endpoints validate session group vs DB on every request | Prevents stale session after reassignment (R1) |
| Per-item errors in bulk update | Response includes `data.errors` array per soldier | Enables inline error display without losing valid records (R3) |
| Deleted flag in history | Attendance history includes `soldier.deleted: true/false` | Admin identifies soft-deleted soldier records (R7) |
| Group name snapshot | History displays `group_name_snapshot`, not current name | Preserves historical accuracy per EC9 |
| Rate limit headers | `Retry-After` on all 429 responses | Enables client retry logic |
| Flattened leader response | Leader attendance response is flatter (no nested groups) | Leader always sees one group |

### 13.3 Remaining Trade-offs

| Trade-off | Rationale |
|---|---|
| No token-based auth | Session cookies work for same-origin clients |
| No ETag / conditional requests | Last-write-wins is acceptable (EC8) |
| No bulk import endpoint | CSV/Excel import is out-of-scope for v1 |
| No attendance deletion endpoint | BR3 prohibits deletion |
| Statistics are read-only aggregates | Relies on PostgreSQL query performance |

### 13.4 Future Endpoint Candidates

| Endpoint | Purpose |
|---|---|
| `POST /api/soldiers/import` | Bulk CSV soldier import |
| `GET /api/attendance/export` | CSV/PDF attendance export |
| `POST /api/auth/refresh` | Sliding session expiration |
| `GET /api/health` | Health check endpoint |

### 13.5 API Consistency Checklist

- [x] All resource collections use plural nouns
- [x] All endpoints use consistent response envelope
- [x] POST returns `201 Created` with resource data
- [x] PUT returns `200 OK` with updated resource data
- [x] DELETE returns `200 OK` with success message
- [x] GET collections support pagination with consistent parameters
- [x] Filtering uses `filter_` prefix convention
- [x] Sorting uses `sort_by` / `sort_order` convention
- [x] Search uses `q` parameter convention
- [x] Error responses include per-field error details with codes
- [x] Auth errors return `401` — never reveal why
- [x] AuthZ errors return `403` — no hints about resource existence
- [x] Not-found returns `404` — no distinction between "not found" and "no access"
- [x] Business rule violations return `409` or `422`
- [x] Rate limiting returns `429` with `Retry-After` header
- [x] Role scoping is server-enforced, never client-driven
- [x] PIN and password are never returned in any response

---

## 14. Endpoint Summary

| Method | URL | Auth | Role | Section |
|---|---|---|---|---|
| `POST` | `/api/auth/admin/login` | No | Public | 3.1 |
| `POST` | `/api/auth/admin/logout` | Yes | admin | 3.2 |
| `POST` | `/api/auth/leader/login` | No | Public | 3.3 |
| `POST` | `/api/auth/leader/logout` | Yes | leader | 3.4 |
| `GET` | `/api/auth/session` | No | Public | 3.5 |
| `GET` | `/api/dashboard/admin` | Yes | admin | 4.1 |
| `GET` | `/api/dashboard/leader` | Yes | leader | 4.2 |
| `GET` | `/api/groups` | Yes | admin | 5.1 |
| `POST` | `/api/groups` | Yes | admin | 5.2 |
| `GET` | `/api/groups/{id}` | Yes | admin | 5.3 |
| `PUT` | `/api/groups/{id}` | Yes | admin | 5.4 |
| `DELETE` | `/api/groups/{id}` | Yes | admin | 5.5 |
| `GET` | `/api/groups/available` | Yes | admin | 5.6 |
| `GET` | `/api/leaders` | Yes | admin | 6.1 |
| `POST` | `/api/leaders` | Yes | admin | 6.2 |
| `GET` | `/api/leaders/{id}` | Yes | admin | 6.3 |
| `PUT` | `/api/leaders/{id}` | Yes | admin | 6.4 |
| `DELETE` | `/api/leaders/{id}` | Yes | admin | 6.5 |
| `POST` | `/api/leaders/{id}/reset-pin` | Yes | admin | 6.6 |
| `GET` | `/api/soldiers` | Yes | admin | 7.1 |
| `POST` | `/api/soldiers` | Yes | admin | 7.2 |
| `GET` | `/api/soldiers/{id}` | Yes | admin | 7.3 |
| `PUT` | `/api/soldiers/{id}` | Yes | admin | 7.4 |
| `DELETE` | `/api/soldiers/{id}` | Yes | admin | 7.5 |
| `POST` | `/api/soldiers/{id}/move` | Yes | admin | 7.6 |
| `GET` | `/api/attendance/today` | Yes | admin/leader | 8.1 |
| `PUT` | `/api/attendance/today` | Yes | leader | 8.2 |
| `GET` | `/api/attendance/history` | Yes | admin/leader | 8.3 |
| `GET` | `/api/attendance/summary/daily` | Yes | admin | 8.4 |
| `GET` | `/api/attendance/summary/group/{id}` | Yes | admin | 8.5 |
| `GET` | `/api/statistics/today` | Yes | admin | 9.1 |
| `GET` | `/api/statistics/historical` | Yes | admin | 9.2 |
| `GET` | `/api/statistics/percentages` | Yes | admin | 9.3 |
| `GET` | `/api/audit-logs` | Yes | admin | 10.1 |
| `GET` | `/api/audit-logs/{id}` | Yes | admin | 10.2 |

**Total endpoints: 33**

---

*End of Document*
