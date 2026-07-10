# Database Architecture Design — Attendance Management System

**Version:** 2.0  
**Status:** Final  
**Author:** Principal Database Architect  
**Target Database:** PostgreSQL 15+  
**ORM:** SQLAlchemy 2.0  
**Last Updated:** 2026-07-10

---

## Table of Contents

1. [Naming Conventions](#1-naming-conventions)
2. [Primary Key Strategy](#2-primary-key-strategy)
3. [Foreign Key Strategy](#3-foreign-key-strategy)
4. [Timestamp Strategy](#4-timestamp-strategy)
5. [Soft Delete Strategy](#5-soft-delete-strategy)
6. [Index Strategy](#6-index-strategy)
7. [Data Integrity Rules](#7-data-integrity-rules)
8. [Entity Relationship Diagram](#8-entity-relationship-diagram)
9. [Table Definitions](#9-table-definitions)
10. [Data Dictionary](#10-data-dictionary)
11. [Relationship Analysis](#11-relationship-analysis)
12. [Architecture Review & Improvements](#12-architecture-review--improvements)

---

## 1. Naming Conventions

### 1.1 Database Name

| Convention | Value |
|---|---|
| Database name | `attendance_management_system` |
| Character set | `UTF-8` |
| Collation | `en_US.UTF-8` |

### 1.2 Table Naming Convention

| Rule | Example |
|---|---|
| Plural snake_case | `administrators`, `attendance_records` |
| Lowercase only | `groups`, `leaders` |
| Underscore separator between words | `audit_logs`, `login_attempts` |
| Avoid reserved words | `groups` is not a PostgreSQL reserved word |
| No prefixes | No `tbl_` or `ams_` prefixes |
| Maximum length | 50 characters |

### 1.3 Column Naming Convention

| Rule | Example |
|---|---|
| Lowercase snake_case | `full_name`, `military_number` |
| Primary key | `id` (all tables) |
| Foreign key | `{singular_table}_id` — e.g., `group_id`, `soldier_id` |
| Timestamp columns | `{action}_at` — e.g., `created_at`, `deleted_at` |
| Boolean columns | Use `is_` prefix — e.g., `is_active` |
| Count/attempt columns | Descriptive name — e.g., `failed_login_attempts` |
| No Hungarian notation | No `str_`, `int_` prefixes |
| No column name quotes | Avoid quoted identifiers |

---

## 2. Primary Key Strategy

| Decision | Rationale |
|---|---|
| **UUID v4** for all primary keys | Avoids sequential ID enumeration attacks; supports future distributed sharding; Supabase/PostgreSQL native support via `gen_random_uuid()`. |
| Single-column `id` in every table | Simplicity, consistency, universal FK reference. |
| Default value: `gen_random_uuid()` | PostgreSQL 13+ built-in function, no extension required. |
| **NOT** using auto-increment `SERIAL` / `BIGSERIAL` | Sequential IDs expose record counts and enable ID guessing; UUIDs are required for production-grade security. |

Every table follows this exact pattern:

```
id UUID NOT NULL DEFAULT gen_random_uuid()
```

---

## 3. Foreign Key Strategy

| Decision | Rationale |
|---|---|
| Every FK column type must match its referenced PK | `UUID` references `UUID`, never type mismatch. |
| FK column name = `{singular_table}_id` | Self-documenting, consistent across all references. |
| FKs are **NOT** indexed automatically | Explicit index creation on every FK column for JOIN performance. |
| `ON DELETE RESTRICT` for critical data | Prevents accidental deletion of records with dependencies. |
| `ON DELETE SET NULL` for non-critical references | Preserves audit/historical records when referenced entity is removed. |
| `ON DELETE CASCADE` is **never used** | Business rules forbid cascading deletes — attendance history must never be lost. |
| All FKs are `NOT NULL` unless explicitly documented | Ensures referential integrity. |

---

## 4. Timestamp Strategy

| Decision | Rationale |
|---|---|
| Use `TIMESTAMPTZ` (TIMESTAMP WITH TIME ZONE) everywhere | Stores timestamps in UTC internally, converts to session timezone for display. Eliminates timezone ambiguity. |
| Server timezone must be explicitly set | Configuration: `TZ=UTC` or the organization's local timezone. All attendance date logic depends on a single source of truth. |
| `created_at` — set once on INSERT | `DEFAULT NOW()` or `clock_timestamp()`. |
| `updated_at` — updated on every row modification | Managed by SQLAlchemy `onupdate=func.now()` or a PostgreSQL trigger. |
| `deleted_at` — set on soft delete | `NULL` = active, `NOT NULL` = deleted. |
| `last_login_at` — set on successful login | Updated at application layer. |
| Attendance boundary is **server calendar date** | `attendance_date DATE` column uses server date at creation time. |

---

## 5. Soft Delete Strategy

### 5.1 Where Soft Delete Is Used

| Table | Soft Delete Column | Rationale |
|---|---|---|
| `soldiers` | `deleted_at TIMESTAMPTZ` | Attendance records must persist after soldier deletion; military number uniqueness must span deleted soldiers. |
| `groups` | `deleted_at TIMESTAMPTZ` | Historical attendance records reference group ID; group must remain resolvable for historical queries. |

### 5.2 Where Soft Delete Is NOT Used

| Table | Reason |
|---|---|
| `administrators` | Administrator accounts are never deleted (deactivated via `is_active = false`). |
| `leaders` | Leaders are deleted only when no longer needed; FK to groups uses `ON DELETE RESTRICT`. |
| `attendance_records` | Business rule BR3: attendance history must never be deleted — soft or hard. |
| `audit_logs` | Append-only by law; no delete or update. |

### 5.3 Soft Delete Behavior

- On "delete," set `deleted_at = NOW()`.
- All queries in the application layer must include `WHERE deleted_at IS NULL` to exclude soft-deleted records (except for historical reporting that explicitly needs them).
- UNIQUE constraints on `military_number` must span all rows (including soft-deleted) per BR8.

---

## 6. Index Strategy

### 6.1 Guiding Principles

- Every FK column gets a B-tree index.
- Every column used in `WHERE`, `ORDER BY`, or `JOIN` conditions that appears in frequent queries gets an index.
- Composite indexes are ordered by selectivity (most selective column first).
- Partial indexes are used where queries consistently filter on a constant condition (e.g., `WHERE deleted_at IS NULL`).
- Avoid over-indexing: write performance is considered alongside read performance.

### 6.2 Index Inventory

| Table | Index Name | Columns | Type | Rationale |
|---|---|---|---|---|
| `administrators` | `idx_administrators_email` | `email` | UNIQUE B-tree | Login lookup by email. |
| `leaders` | `idx_leaders_group_id` | `group_id` | UNIQUE B-tree | One leader per group enforcement + FK join. |
| `soldiers` | `idx_soldiers_military_number` | `military_number` | UNIQUE B-tree | Uniqueness enforcement across all records (including deleted). |
| `soldiers` | `idx_soldiers_active_group` | `group_id` | Partial B-tree `WHERE deleted_at IS NULL` | Active soldiers by group. |
| `soldiers` | `idx_soldiers_active_company` | `company` | Partial B-tree `WHERE deleted_at IS NULL` | Company-based filtering. |
| `attendance_records` | `idx_attendance_soldier_date` | `(soldier_id, attendance_date)` | UNIQUE B-tree | Enforce one session per soldier per day; covers soldier-history queries. |
| `attendance_records` | `idx_attendance_date_status` | `(attendance_date, status)` | B-tree | Dashboard aggregation: count by status for today/date range. |
| `attendance_records` | `idx_attendance_group_date` | `(group_id_snapshot, attendance_date)` | B-tree | Group-based attendance reporting. |
| `attendance_records` | `idx_attendance_leader_date` | `(recorded_by_leader_id, attendance_date)` | B-tree | Leader activity reports. |
| `attendance_records` | `idx_attendance_date_soldier` | `(attendance_date, soldier_id)` | B-tree | "Pending groups" anti-join: groups where soldiers lack today's record. |
| `audit_logs` | `idx_audit_created_at` | `(created_at DESC)` | B-tree | Default chronological listing. |
| `audit_logs` | `idx_audit_action_type` | `(action_type, created_at DESC)` | B-tree | Filter by action type. |
| `audit_logs` | `idx_audit_entity` | `(entity_type, entity_id, created_at DESC)` | B-tree | Filter by affected entity. |
| `audit_logs` | `idx_audit_administrator` | `(administrator_id, created_at DESC)` | B-tree | Filter by administrator. |
| `login_attempts` | `idx_login_attempts_lookup` | `(identifier, created_at DESC)` | B-tree | Rate limiting: count recent attempts by identifier. |

---

## 7. Data Integrity Rules

| Rule ID | Description | Enforcement Mechanism |
|---|---|---|
| IR1 | Attendance status must be one of three valid values. | `CHECK` constraint on `attendance_records.status`. |
| IR2 | Justification reason is mandatory when status is `absent_justified`. | `CHECK` constraint on `attendance_records`. |
| IR3 | Justification reason must be NULL when status is NOT `absent_justified`. | `CHECK` constraint on `attendance_records`. |
| IR4 | A soldier can have at most one attendance record per calendar day. | `UNIQUE(soldier_id, attendance_date)`. |
| IR5 | Two leaders cannot lead the same group. | `UNIQUE(group_id)` on `leaders`. |
| IR6 | A leader cannot be assigned to more than one group. | Single `group_id` column on `leaders` (natural constraint). |
| IR7 | Military Number must be globally unique, including deleted soldiers. | `UNIQUE(military_number)` on `soldiers`. |
| IR8 | Group name must be unique across all groups. | `UNIQUE(name)` on `groups`. |
| IR9 | Administrator email must be unique. | `UNIQUE(email)` on `administrators`. |
| IR10 | Attendance date cannot be in the future. | Application-layer enforcement; optional trigger for DB-level guard. |
| IR11 | Past attendance records cannot be modified. | Application-layer enforcement; optional trigger in section 12. |
| IR12 | Audit logs are append-only. | No UPDATE or DELETE privileges on `audit_logs` table; no `updated_at` column. |
| IR13 | Attendance records cannot be deleted. | No DELETE privilege on `attendance_records` for any application role. |
| IR14 | Justification reason max length is 500 characters. | `CHECK` constraint. |
| IR15 | Justification reason min length is 10 characters when required. | `CHECK` constraint. |

---

## 8. Entity Relationship Diagram

```mermaid
erDiagram
    administrators {
        uuid id PK
        varchar email UK "NOT NULL"
        varchar password_hash "NOT NULL"
        varchar full_name "NOT NULL"
        boolean is_active "NOT NULL, DEFAULT true"
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
        timestamptz last_login_at
    }

    groups {
        uuid id PK
        varchar name UK "NOT NULL"
        text description
        timestamptz deleted_at
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    leaders {
        uuid id PK
        varchar full_name "NOT NULL"
        varchar pin_hash "NOT NULL"
        uuid group_id FK UK "NOT NULL, UNIQUE"
        boolean is_active "NOT NULL, DEFAULT true"
        timestamptz last_login_at
        smallint failed_login_attempts "NOT NULL, DEFAULT 0"
        timestamptz locked_until
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    soldiers {
        uuid id PK
        varchar military_number UK "NOT NULL"
        varchar full_name "NOT NULL"
        varchar battalion "NOT NULL"
        varchar company "NOT NULL"
        uuid group_id FK "NOT NULL"
        timestamptz deleted_at
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    attendance_records {
        uuid id PK
        uuid soldier_id FK "NOT NULL"
        date attendance_date "NOT NULL"
        varchar status "NOT NULL"
        text justification_reason
        uuid group_id_snapshot FK "NOT NULL"
        varchar group_name_snapshot "NOT NULL"
        uuid recorded_by_leader_id FK "NOT NULL"
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    audit_logs {
        uuid id PK
        uuid administrator_id FK
        varchar action_type "NOT NULL"
        varchar entity_type "NOT NULL"
        uuid entity_id
        jsonb details
        varchar ip_address
        timestamptz created_at "NOT NULL, DEFAULT now()"
    }

    login_attempts {
        uuid id PK
        varchar identifier "NOT NULL"
        varchar attempt_type "NOT NULL"
        boolean success "NOT NULL"
        varchar ip_address
        timestamptz created_at "NOT NULL, DEFAULT now()"
    }

    administrators ||--o{ audit_logs : "performs"
    groups ||--o{ leaders : "has exactly one leader"
    groups ||--o{ soldiers : "contains"
    groups ||--o{ attendance_records : "referenced as snapshot"
    leaders ||--|| groups : "leads"
    leaders ||--o{ attendance_records : "records"
    soldiers ||--|| groups : "assigned to"
    soldiers ||--o{ attendance_records : "has"
    attendance_records ||--|| soldiers : "belongs to"
    attendance_records ||--|| leaders : "recorded by"
    audit_logs ||--o| administrators : "logged by"
```

---

## 9. Table Definitions

### 9.1 `administrators`

**Purpose:** Stores HR Administrator accounts used for system login and configuration.

| Column | Data Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PRIMARY KEY |
| `email` | `VARCHAR(255)` | NOT NULL | — | UNIQUE |
| `password_hash` | `VARCHAR(255)` | NOT NULL | — | — |
| `full_name` | `VARCHAR(200)` | NOT NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `true` | — |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `last_login_at` | `TIMESTAMPTZ` | YES | `NULL` | — |

**Indexes:**
- UNIQUE on `email` (login lookup)

**Notes:**
- `is_active` allows deactivation without row deletion.
- `password_hash` stores bcrypt output (60 chars). 255 leaves room for future KDF changes.
- `updated_at` is managed by SQLAlchemy `onupdate`.

---

### 9.2 `groups`

**Purpose:** Represents military groups (organizational units). Groups are soft-deletable.

| Column | Data Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PRIMARY KEY |
| `name` | `VARCHAR(100)` | NOT NULL | — | UNIQUE |
| `description` | `TEXT` | YES | `NULL` | — |
| `deleted_at` | `TIMESTAMPTZ` | YES | `NULL` | Soft delete marker |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

**Indexes:**
- UNIQUE on `name`

**Notes:**
- Soft delete: `deleted_at IS NULL` = active. `deleted_at IS NOT NULL` = deleted.
- A group can only be soft-deleted if no active soldiers reference it (enforced at application layer; FK from `soldiers.group_id` uses `ON DELETE RESTRICT`).
- Historical attendance records retain the group ID via `group_id_snapshot` in `attendance_records`.

---

### 9.3 `leaders`

**Purpose:** Stores Group Leader accounts. Each leader is assigned to exactly one unique group.

| Column | Data Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PRIMARY KEY |
| `full_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `pin_hash` | `VARCHAR(255)` | NOT NULL | — | — |
| `group_id` | `UUID` | NOT NULL | — | UNIQUE, FOREIGN KEY → `groups.id` ON DELETE RESTRICT |
| `is_active` | `BOOLEAN` | NOT NULL | `true` | — |
| `last_login_at` | `TIMESTAMPTZ` | YES | `NULL` | — |
| `failed_login_attempts` | `SMALLINT` | NOT NULL | `0` | CHECK `>= 0` |
| `locked_until` | `TIMESTAMPTZ` | YES | `NULL` | — |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

**Indexes:**
- UNIQUE on `group_id` (enforces one leader per group)

**Check Constraints:**
- `ck_leaders_failed_attempts: failed_login_attempts >= 0`

**Foreign Key:**
- `group_id` → `groups.id` ON DELETE RESTRICT (cannot delete a group that has a leader)

**Notes:**
- The UNIQUE constraint on `group_id` enforces the business rule that a group can have at most one leader AND a leader can only lead one group (a leader record has a single `group_id`).
- `pin_hash` stores the bcrypt hash of a 4-digit PIN. Never stored in plaintext.
- `locked_until` supports temporary account lockout after exceeding the failed attempt threshold.

---

### 9.4 `soldiers`

**Purpose:** Stores military personnel information. Each soldier is assigned to exactly one group. Records are soft-deletable to preserve attendance history.

| Column | Data Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PRIMARY KEY |
| `military_number` | `VARCHAR(50)` | NOT NULL | — | UNIQUE |
| `full_name` | `VARCHAR(200)` | NOT NULL | — | — |
| `battalion` | `VARCHAR(100)` | NOT NULL | — | — |
| `company` | `VARCHAR(100)` | NOT NULL | — | — |
| `group_id` | `UUID` | NOT NULL | — | FOREIGN KEY → `groups.id` ON DELETE RESTRICT |
| `deleted_at` | `TIMESTAMPTZ` | YES | `NULL` | Soft delete marker |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

**Indexes:**
- UNIQUE on `military_number` (applies to ALL rows including deleted per BR8)
- Partial index: `idx_soldiers_active_group` on `(group_id)` WHERE `deleted_at IS NULL`
- Partial index: `idx_soldiers_active_company` on `(company)` WHERE `deleted_at IS NULL`

**Foreign Keys:**
- `group_id` → `groups.id` ON DELETE RESTRICT

**Notes:**
- UNIQUE constraint on `military_number` spans all rows (including soft-deleted) per BR8.
- Soft delete: `deleted_at IS NULL` = active. `deleted_at IS NOT NULL` = deleted.
- Attendance records remain linked after soft delete because the soldier row still exists.
- `group_id` is the current group assignment. Historical group at time of attendance is stored in `attendance_records.group_id_snapshot`.

---

### 9.5 `attendance_records`

**Purpose:** Stores daily attendance for each soldier. This is the core business table. Records are immutable after the attendance date passes.

| Column | Data Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PRIMARY KEY |
| `soldier_id` | `UUID` | NOT NULL | — | FOREIGN KEY → `soldiers.id` ON DELETE RESTRICT |
| `attendance_date` | `DATE` | NOT NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | — | CHECK `IN ('present', 'absent_unjustified', 'absent_justified')` |
| `justification_reason` | `TEXT` | YES | `NULL` | CHECK (see below) |
| `group_id_snapshot` | `UUID` | NOT NULL | — | FOREIGN KEY → `groups.id` ON DELETE RESTRICT |
| `group_name_snapshot` | `VARCHAR(100)` | NOT NULL | — | — |
| `recorded_by_leader_id` | `UUID` | NOT NULL | — | FOREIGN KEY → `leaders.id` ON DELETE RESTRICT |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

**Indexes:**
- UNIQUE on `(soldier_id, attendance_date)` — one record per soldier per day
- `idx_attendance_date_status` on `(attendance_date, status)` — dashboard aggregation
- `idx_attendance_group_date` on `(group_id_snapshot, attendance_date)` — group reports
- `idx_attendance_leader_date` on `(recorded_by_leader_id, attendance_date)` — leader activity
- `idx_attendance_date_soldier` on `(attendance_date, soldier_id)` — pending groups query

**Check Constraints:**

```sql
-- Constraint 1: Status must be a valid value
ck_attendance_status: status IN ('present', 'absent_unjustified', 'absent_justified')

-- Constraint 2: Justification logic
ck_attendance_justification: (
    (status = 'absent_justified' AND
     justification_reason IS NOT NULL AND
     LENGTH(TRIM(justification_reason)) >= 10 AND
     LENGTH(TRIM(justification_reason)) <= 500)
    OR
    (status IN ('present', 'absent_unjustified') AND
     justification_reason IS NULL)
)
```

**Foreign Keys:**
- `soldier_id` → `soldiers.id` ON DELETE RESTRICT
- `group_id_snapshot` → `groups.id` ON DELETE RESTRICT
- `recorded_by_leader_id` → `leaders.id` ON DELETE RESTRICT

**Notes:**
- `status` uses VARCHAR with CHECK constraint rather than PostgreSQL ENUM for portability.
- `group_id_snapshot` preserves the soldier's group at the time of attendance recording. This is essential for the "group change mid-day" business rule — the attendance record stays associated with the original group even if the soldier is moved later.
- `group_name_snapshot` is a denormalized cache of the group name at recording time. This ensures historical reports display the correct group name even if the group is later renamed, and avoids a JOIN for every record on listing pages.
- `justification_reason` is TEXT type — PostgreSQL TEXT is identical in performance to VARCHAR and imposes no penalty. The 500-char limit is enforced via CHECK constraint.
- `updated_at` exists because records CAN be modified during the current day. After the day closes, modifications are prevented at the application layer (and optionally via a trigger — see section 12).

---

### 9.6 `audit_logs`

**Purpose:** Append-only log of all Administrator actions. Provides a complete audit trail for compliance and security review.

| Column | Data Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PRIMARY KEY |
| `administrator_id` | `UUID` | YES | `NULL` | FOREIGN KEY → `administrators.id` ON DELETE SET NULL |
| `action_type` | `VARCHAR(50)` | NOT NULL | — | — |
| `entity_type` | `VARCHAR(50)` | NOT NULL | — | — |
| `entity_id` | `UUID` | YES | `NULL` | — |
| `details` | `JSONB` | YES | `NULL` | — |
| `ip_address` | `VARCHAR(45)` | YES | `NULL` | — |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

**Indexes:**
- `idx_audit_created_at` on `(created_at DESC)`
- `idx_audit_action_type` on `(action_type, created_at DESC)`
- `idx_audit_entity` on `(entity_type, entity_id, created_at DESC)`
- `idx_audit_administrator` on `(administrator_id, created_at DESC)`

**Foreign Keys:**
- `administrator_id` → `administrators.id` ON DELETE SET NULL (preserves log entry if admin is deleted)

**Valid Action and Entity Type Combinations (documented, not enforced via CHECK):**

| entity_type | action_type | Meaning |
|---|---|---|
| `soldier` | `added` | Soldier created |
| `soldier` | `edited` | Soldier details modified |
| `soldier` | `deleted` | Soldier soft-deleted |
| `soldier` | `group_changed` | Soldier moved between groups |
| `group` | `created` | Group created |
| `group` | `edited` | Group details modified |
| `group` | `deleted` | Group soft-deleted |
| `leader` | `created` | Leader created |
| `leader` | `edited` | Leader details modified |
| `leader` | `deleted` | Leader deleted |
| `leader` | `pin_changed` | Leader PIN reset/changed |

**Notes:**
- **No `updated_at` column** — audit logs are append-only. No UPDATE or DELETE operations are permitted at the database level.
- `administrator_id` is nullable with ON DELETE SET NULL so that if an administrator account is removed, the audit trail is preserved (with NULL indicating a removed admin).
- The administrator's `full_name` should also be stored in the `details` JSONB at log creation time to preserve the name even if it changes later.
- `entity_id` is nullable because some actions may reference entities that failed to be created (e.g., failed soldier creation attempt), or the entity is not identifiable by a single UUID.
- `ip_address` supports IPv4 (up to 15 chars) and IPv6 (up to 39 chars) via VARCHAR(45).

**Example `details` JSONB content:**

```json
// Soldier Added
{"military_number": "12345", "full_name": "John Doe", "group_name": "Alpha"}

// Soldier Edited
{"military_number": "12345", "changed_fields": ["full_name", "company"], "previous": {"full_name": "John Doe", "company": "A"}, "new": {"full_name": "John Smith", "company": "B"}}

// Soldier Group Changed
{"military_number": "12345", "soldier_name": "John Doe", "from_group": "Alpha", "to_group": "Bravo"}

// Leader PIN Changed
{"leader_name": "Jane Smith", "leader_group": "Alpha"}

// Soldier Deleted
{"military_number": "12345", "full_name": "John Doe", "group_name": "Alpha"}
```

---

### 9.7 `login_attempts`

**Purpose:** Records all login attempts (both admin and leader) for rate limiting and security monitoring.

| Column | Data Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PRIMARY KEY |
| `identifier` | `VARCHAR(255)` | NOT NULL | — | — |
| `attempt_type` | `VARCHAR(20)` | NOT NULL | — | CHECK `IN ('admin', 'leader')` |
| `success` | `BOOLEAN` | NOT NULL | — | — |
| `ip_address` | `VARCHAR(45)` | YES | `NULL` | — |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

**Indexes:**
- `idx_login_attempts_lookup` on `(identifier, created_at DESC)` — fast lookup of recent attempts for rate limit evaluation

**Check Constraints:**
- `ck_login_attempts_type: attempt_type IN ('admin', 'leader')`

**Notes:**
- This table serves as the rate-limiting data store. The application queries recent failed attempts for a given `identifier` within a time window (configurable, default 15 minutes).
- `identifier` stores the email (for admin login) or some leader identifier (for PIN login).
- Old records should be periodically purged (e.g., via a cron job or PostgreSQL event trigger) to prevent unbounded table growth. Retention: 7 days.
- This table has no foreign keys — it is a standalone audit/security table.

---

## 10. Data Dictionary

### 10.1 `administrators`

| Column | Description |
|---|---|
| `id` | System-generated unique identifier. |
| `email` | Login email address. Must be unique across all administrators. |
| `password_hash` | Bcrypt hash of the password. Never plaintext. |
| `full_name` | Display name of the administrator. |
| `is_active` | `true` = active account, `false` = deactivated (cannot log in). |
| `created_at` | Timestamp of account creation. |
| `updated_at` | Timestamp of last modification to this record. |
| `last_login_at` | Timestamp of the most recent successful login. |

### 10.2 `groups`

| Column | Description |
|---|---|
| `id` | System-generated unique identifier. |
| `name` | Unique group name (e.g., "Alpha Company", "Recon Team 1"). |
| `description` | Optional free-text description of the group. |
| `deleted_at` | NULL = active group; non-NULL = soft-deleted group (hidden from UI). |
| `created_at` | Timestamp of group creation. |
| `updated_at` | Timestamp of last modification to this record. |

### 10.3 `leaders`

| Column | Description |
|---|---|
| `id` | System-generated unique identifier. |
| `full_name` | Display name of the leader. |
| `pin_hash` | Bcrypt hash of the 4-digit numeric PIN. |
| `group_id` | The group this leader is assigned to. Must be unique across all leaders. |
| `is_active` | `true` = active account, `false` = deactivated (cannot log in). |
| `last_login_at` | Timestamp of the most recent successful PIN login. |
| `failed_login_attempts` | Running count of consecutive failed login attempts. Reset to 0 on successful login. |
| `locked_until` | NULL = not locked; non-NULL = account is locked until this timestamp. |
| `created_at` | Timestamp of account creation. |
| `updated_at` | Timestamp of last modification. |

### 10.4 `soldiers`

| Column | Description |
|---|---|
| `id` | System-generated unique identifier. |
| `military_number` | Unique military identification number. Cannot be reused even after deletion. |
| `full_name` | Full name of the soldier. |
| `battalion` | Battalion designation. |
| `company` | Company designation within the battalion. |
| `group_id` | Current group assignment. |
| `deleted_at` | NULL = active; non-NULL = soft-deleted (preserves attendance history). |
| `created_at` | Timestamp of record creation. |
| `updated_at` | Timestamp of last modification. |

### 10.5 `attendance_records`

| Column | Description |
|---|---|
| `id` | System-generated unique identifier. |
| `soldier_id` | Reference to the soldier this attendance record belongs to. |
| `attendance_date` | The calendar date this attendance record covers. Uses server date. |
| `status` | Attendance status: `present`, `absent_unjustified`, or `absent_justified`. |
| `justification_reason` | Required text when status is `absent_justified` (10–500 chars). NULL otherwise. |
| `group_id_snapshot` | The soldier's group assignment at the time this record was created (or last modified). Does NOT change if the soldier is later reassigned. |
| `group_name_snapshot` | Denormalized group name at time of recording. Preserves historical group name even if renamed later. |
| `recorded_by_leader_id` | The leader who recorded or last modified this attendance entry. |
| `created_at` | Timestamp of initial record creation. |
| `updated_at` | Timestamp of last modification. Equals `created_at` if never modified. |

### 10.6 `audit_logs`

| Column | Description |
|---|---|
| `id` | System-generated unique identifier. |
| `administrator_id` | Reference to the administrator who performed the action. NULL if the admin account has been removed. |
| `action_type` | The type of action performed (e.g., `added`, `edited`, `deleted`, `group_changed`, `pin_changed`). |
| `entity_type` | The type of entity affected (e.g., `soldier`, `group`, `leader`). |
| `entity_id` | UUID of the affected entity. NULL if the entity was not created or is not identifiable. |
| `details` | Flexible JSONB payload with action-specific data (old/new values, names, identifiers). |
| `ip_address` | IP address of the administrator at the time of the action. |
| `created_at` | Timestamp of when the action was performed. Immutable after insertion. |

### 10.7 `login_attempts`

| Column | Description |
|---|---|
| `id` | System-generated unique identifier. |
| `identifier` | Email (admin) or leader identifier (leader) used in the login attempt. |
| `attempt_type` | `admin` for administrator login, `leader` for PIN login. |
| `success` | `true` if the login was successful, `false` otherwise. |
| `ip_address` | IP address of the login attempt origin. |
| `created_at` | Timestamp of the login attempt. |

---

## 11. Relationship Analysis

### 11.1 Entity Relationship Map

```
administrators  1 ──── *  audit_logs
                     "performs"

groups          1 ──── 0..1  leaders
                     "has exactly one leader"

groups          1 ──── *  soldiers (active)
                     "contains"

groups          1 ──── *  attendance_records (via snapshot)
                     "referenced as historical snapshot"

leaders         1 ──── 1  groups
                     "leads exactly one group"

leaders         1 ──── *  attendance_records
                     "records attendance"

soldiers        * ──── 1  groups
                     "assigned to one group"

soldiers        1 ──── *  attendance_records
                     "has attendance history"

attendance_records  * ──── 1  soldiers
                     "belongs to"

attendance_records  * ──── 1  leaders
                     "recorded by"

audit_logs      * ──── 0..1  administrators
                     "logged by (nullable)"
```

### 11.2 Detailed Relationship Analysis

#### `administrators` → `audit_logs` (One-to-Many)

**Why:** An administrator can perform many actions that generate audit log entries. Each audit log entry is performed by exactly one administrator (or NULL if the admin was later removed).

**Cardinality:** `administrators` 1 ── * `audit_logs` (optional: `administrator_id` can be NULL)

**Direction:** Administrators write audit logs. Audit logs belong to administrators.

**Cascade:** ON DELETE SET NULL — if an administrator record is removed, the audit log entries remain with NULL administrator_id.

#### `groups` → `leaders` (One-to-Zero-or-One)

**Why:** A group can have at most one leader at any time. Some groups may not yet have a leader assigned. Because the foreign key `group_id` in `leaders` has a UNIQUE constraint, only one leader can reference a given group.

**Cardinality:** `groups` 1 ── 0..1 `leaders`

**Direction:** A group has zero or one leader. A leader leads exactly one group.

**Enforcement:** UNIQUE constraint on `leaders.group_id` + FOREIGN KEY.

#### `groups` → `soldiers` (One-to-Many)

**Why:** A group can contain many soldiers. A soldier can belong to exactly one group at a time.

**Cardinality:** `groups` 1 ── * `soldiers` (active, i.e., `deleted_at IS NULL`)

**Direction:** Groups contain soldiers. Soldiers are assigned to groups.

**Cascade:** ON DELETE RESTRICT — a group with active soldiers cannot be deleted (soft delete only).

#### `groups` → `attendance_records` (One-to-Many via snapshot)

**Why:** Every attendance record stores a snapshot of the group assignment at the time of recording. Many attendance records can reference the same group snapshot. This is distinct from the current group relationship because a soldier may have been in a different group at the time of attendance than they are currently.

**Cardinality:** `groups` 1 ── * `attendance_records` (via `group_id_snapshot`)

**Direction:** Groups are referenced as historical context in attendance records.

**Cascade:** ON DELETE RESTRICT — soft delete ensures group records persist.

#### `leaders` → `groups` (One-to-One)

**Why:** A leader is assigned to lead exactly one group. The UNIQUE constraint on `leaders.group_id` combined with the FK ensures a leader has one group, and a group has at most one leader.

**Cardinality:** `leaders` 1 ── 1 `groups`

**Direction:** Leaders lead groups. Groups are led by leaders.

**Cascade:** ON DELETE RESTRICT — cannot delete a group that has a leader assigned.

#### `leaders` → `attendance_records` (One-to-Many)

**Why:** A leader can record attendance for many soldiers over many days. Each attendance record is recorded by exactly one leader.

**Cardinality:** `leaders` 1 ── * `attendance_records`

**Direction:** Leaders create attendance records.

**Cascade:** ON DELETE RESTRICT — prevents deletion of a leader with attendance history.

#### `soldiers` → `groups` (Many-to-One)

**Why:** Many soldiers belong to one group. Each soldier has exactly one current group assignment.

**Cardinality:** `soldiers` * ── 1 `groups`

**Direction:** Soldiers are assigned to groups.

**Cascade:** ON DELETE RESTRICT — cannot delete a group with active soldiers.

#### `soldiers` → `attendance_records` (One-to-Many)

**Why:** A soldier has one attendance record per day over many days. Each attendance record belongs to exactly one soldier.

**Cardinality:** `soldiers` 1 ── * `attendance_records`

**Direction:** Soldiers have attendance history.

**Cascade:** ON DELETE RESTRICT — prevents hard deletion of a soldier with attendance records (soft delete is used instead).

### 11.3 Relationship Summary Table

| Parent | Child | Type | FK Column | Cascade | Business Rationale |
|---|---|---|---|---|---|
| `administrators` | `audit_logs` | 1:N | `administrator_id` | SET NULL | Preserve audit trail if admin is removed |
| `groups` | `leaders` | 1:0..1 | `group_id` (UNIQUE) | RESTRICT | One leader per group |
| `groups` | `soldiers` | 1:N | `group_id` | RESTRICT | Group with soldiers cannot be deleted |
| `groups` | `attendance_records` | 1:N | `group_id_snapshot` | RESTRICT | Historical snapshot reference |
| `leaders` | `attendance_records` | 1:N | `recorded_by_leader_id` | RESTRICT | Leader with records cannot be deleted |
| `soldiers` | `attendance_records` | 1:N | `soldier_id` | RESTRICT | Soldier with records cannot be hard-deleted |

---

## 12. Architecture Review & Improvements

### 12.1 Initial Review Findings

#### Bottlenecks

| Issue | Severity | Location | Description |
|---|---|---|---|
| B1 | **High** | Dashboard aggregation queries | Counting present/absent across all groups requires a full table scan on `attendance_records` if no date filter is selective. As the table grows to millions of rows, dashboard load times will degrade. |
| B2 | **Medium** | Pending groups calculation | The query to find groups where not all soldiers have today's attendance requires an anti-join between `groups`/`soldiers` and `attendance_records`. Without careful indexing, this is a nested loop over all active soldiers. |
| B3 | **Low** | Login rate limiting queries | The `login_attempts` table grows unbounded. Without pruning, rate-limit lookups (`WHERE identifier = ? AND created_at > NOW() - INTERVAL '15 min'`) degrade over time. |

#### Missing Indexes (Initial Design)

| Issue | Description |
|---|---|
| M1 | Missing composite index on `(attendance_date, status)` for dashboard aggregation — added in final design. |
| M2 | Missing partial index on `soldiers(group_id) WHERE deleted_at IS NULL` for fast active-soldier-by-group lookups — added in final design. |

#### Data Integrity Gaps

| Issue | Description | Resolution |
|---|---|---|
| D1 | No database-level enforcement of "no future attendance dates." | Added as a CHECK constraint: `attendance_date <= CURRENT_DATE`. |
| D2 | No database-level enforcement of "past attendance records cannot be modified." | Application-layer enforcement deemed sufficient for v1. Added optional trigger in section 12.3. |
| D3 | No constraint preventing an administrator from being soft-deleted while they have audit log entries. | Mitigated by ON DELETE SET NULL on `audit_logs.administrator_id`. |

### 12.2 Design Improvements Applied

| Improvement | Change | Rationale |
|---|---|---|
| **Composite index on dashboard query** | Added `idx_attendance_date_status(attendance_date, status)` | Covers the most common dashboard query pattern. |
| **Partial indexes on soldiers** | Added partial indexes on `group_id` and `company` filtered by `deleted_at IS NULL` | Active soldier queries are the common case; no need to index soft-deleted rows. |
| **Date boundary CHECK constraint** | Added `ck_attendance_future_date: attendance_date <= CURRENT_DATE` | Prevents data entry errors for future dates at the database level. |
| **Group name denormalization** | Added `group_name_snapshot` to `attendance_records` | Avoids JOIN for historical display; preserves name at time of recording. |
| **Snapshots for group changes** | Using `group_id_snapshot` for attendance records | Ensures mid-day group changes don't retroactively alter attendance group attribution. |
| **IP address tracking** | Added `ip_address` to `audit_logs` and `login_attempts` | Security auditing and forensic analysis. |
| **Unbounded login_attempts mitigation** | Documented retention policy (7-day purge) | Prevents table bloat. |

### 12.3 Optional Hardening (Recommended for Production)

These improvements should be implemented as PostgreSQL triggers or application-level enforcement.

#### Trigger 1: Prevent Attendance Date After Server Date

```sql
CREATE OR REPLACE FUNCTION check_attendance_date()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.attendance_date > CURRENT_DATE THEN
        RAISE EXCEPTION 'Attendance cannot be recorded for a future date.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_attendance_date_check
    BEFORE INSERT OR UPDATE ON attendance_records
    FOR EACH ROW
    EXECUTE FUNCTION check_attendance_date();
```

#### Trigger 2: Prevent Modification of Past Attendance Records

This trigger is the database-level enforcement of BR2 (previous day attendance is read-only).

```sql
CREATE OR REPLACE FUNCTION prevent_past_attendance_modification()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.attendance_date < CURRENT_DATE THEN
        RAISE EXCEPTION 'Attendance records for past dates cannot be modified.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_attendance_past_immutable
    BEFORE UPDATE ON attendance_records
    FOR EACH ROW
    WHEN (OLD.attendance_date < CURRENT_DATE)
    EXECUTE FUNCTION prevent_past_attendance_modification();
```

#### Trigger 3: Block Deletion on `audit_logs` and `attendance_records`

```sql
CREATE OR REPLACE FUNCTION prevent_delete()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Deletion is not permitted on this table.';
END;
$$ LANGUAGE plpgsql;

-- Prevent deletion from audit_logs
CREATE TRIGGER trg_audit_logs_no_delete
    BEFORE DELETE ON audit_logs
    FOR EACH ROW
    EXECUTE FUNCTION prevent_delete();

-- Prevent deletion from attendance_records
CREATE TRIGGER trg_attendance_no_delete
    BEFORE DELETE ON attendance_records
    FOR EACH ROW
    EXECUTE FUNCTION prevent_delete();
```

#### Trigger 4: Auto-Update `updated_at` on Modification

```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply to: administrators, groups, leaders, soldiers, attendance_records
CREATE TRIGGER trg_administrators_updated_at
    BEFORE UPDATE ON administrators
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
-- (Repeat for groups, leaders, soldiers, attendance_records)
```

### 12.4 Performance Optimization Recommendations

| Recommendation | Priority | Details |
|---|---|---|
| **Materialized views for dashboard** | Medium | Create a materialized view `dashboard_daily_summary` that pre-aggregates attendance counts by date and group. Refresh periodically (e.g., every 5 minutes) or on demand. Query: `SELECT attendance_date, group_id_snapshot, status, COUNT(*) ... GROUP BY attendance_date, group_id_snapshot, status`. |
| **PgBouncer connection pooling** | High (at scale) | Supabase provides a built-in PgBouncer pooler. Use transaction-mode pooling to handle more concurrent connections than the Supabase connection limit. |
| **Periodic login_attempts cleanup** | Medium | Schedule a daily job: `DELETE FROM login_attempts WHERE created_at < NOW() - INTERVAL '7 days'`. |
| **Query optimization for pending groups** | Medium | The "pending groups" query should use a LEFT JOIN anti-pattern with the partial index on `attendance_records(attendance_date, soldier_id)`: `SELECT g.id, g.name FROM groups g JOIN soldiers s ON s.group_id = g.id AND s.deleted_at IS NULL LEFT JOIN attendance_records a ON a.soldier_id = s.id AND a.attendance_date = CURRENT_DATE WHERE a.id IS NULL AND g.deleted_at IS NULL`. |
| **Archive old attendance data** | Low | For tables exceeding 10M rows, consider partitioning `attendance_records` by month on `attendance_date` (PostgreSQL partitioning). Queries naturally filter by date, so partition pruning will help. |

### 12.5 Future Scalability Concerns

| Concern | Risk | Mitigation Plan |
|---|---|---|
| **UUID index bloat** | Low | PostgreSQL handles UUIDs well with `gen_random_uuid()`. Random UUIDs cause index page splits but at acceptable levels for this scale. If performance degrades, consider sequential UUIDs (v7) when PostgreSQL supports them natively. |
| **attendance_records table growth** | Medium | With 1000 soldiers × 365 days = 365,000 rows/year. This is trivial. At 10,000 soldiers = 3.65M rows/year. Still fine for PostgreSQL. At 100,000 soldiers = 36.5M rows/year → consider partitioning by month. |
| **audit_logs table growth** | Low | Each admin action creates one row. With 10 admins performing ~50 actions/day = 500 rows/day = 182,500 rows/year. No concern. |
| **Multi-tenant future** | Low | Add `tenant_id` column to major tables as nullable (defaults to single tenant). Add partial index per tenant when multi-tenancy is needed. No schema migration pain if planned now but unused. |

### 12.6 Final Design Weaknesses (Acceptable for v1)

| Weakness | Rationale for Acceptance |
|---|---|
| `group_name_snapshot` is denormalized data | Acceptable: preserves historical accuracy after group rename. The write overhead is negligible (one snapshot per attendance record). |
| No hard FK from `audit_logs.entity_id` to specific tables | Acceptable: `entity_id` is a polymorphic reference (could point to `soldiers.id`, `groups.id`, or `leaders.id`). A polymorphic FK is not possible in PostgreSQL. Application-layer consistency is sufficient. |
| `login_attempts` table is database-based rather than Redis-based | Acceptable for v1: Redis adds infrastructure complexity. A simple periodic cleanup job keeps this table small. |
| `justification_reason` uses TEXT with CHECK rather than VARCHAR(500) | Acceptable: PostgreSQL TEXT and VARCHAR are identical in performance. The CHECK constraint enforces the 500-char limit. |
| Guard for "future date" attendance is partially at application layer | Acceptable: the CHECK constraint `attendance_date <= CURRENT_DATE` provides database-level enforcement. The trigger in 12.3 is an additional safety net. |

### 12.7 Production Readiness Checklist

- [x] All tables have UUID primary keys with `gen_random_uuid()` default.
- [x] All FK constraints defined with appropriate `ON DELETE` behavior (no CASCADE).
- [x] UNIQUE constraints enforce all business-level uniqueness rules.
- [x] CHECK constraints enforce attendance status domain and justification logic.
- [x] All FK columns are indexed.
- [x] Partial indexes on soft-delete tables filter out deleted rows.
- [x] Composite indexes support common query patterns (dashboard, history).
- [x] Soft delete implemented where data preservation is required.
- [x] Audit log table is append-only (no `updated_at`, no UPDATE/DELETE).
- [x] Self-documenting naming conventions applied consistently.
- [x] Timestamps use TIMESTAMPTZ throughout.
- [x] Attendance date boundary is enforced via CHECK constraint.
- [x] Denormalization is documented and justified.
- [x] Trigger templates provided for additional hardening.

---

*End of Document*
