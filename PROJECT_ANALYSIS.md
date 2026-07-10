# Attendance Management System — Software Requirements Specification

**Version:** 1.0  
**Status:** Draft  
**Author:** Senior Software Architect  
**Last Updated:** 2026-07-10

---

## 1. Executive Summary

The Attendance Management System (AMS) is a web-based internal tool designed for HR departments to manage daily military attendance tracking. The system replaces paper-based or spreadsheet-driven workflows with a role-based digital platform. Two distinct user roles participate: HR Administrators who configure the system and oversee all attendance data, and Group Leaders who record attendance exclusively for their assigned soldiers. The system enforces strict business rules — only one attendance session per day, same-day editability only, immutable historical records, and mandatory justification for absent-with-reason entries. AMS is built on a Flask backend with SQLAlchemy ORM, a PostgreSQL database hosted on Supabase, and an HTML/Tailwind CSS/Alpine.js frontend, deployed on Render.

---

## 2. System Goals

| ID | Goal |
|---|---|
| G1 | Provide a centralized, real-time attendance tracking platform for military personnel. |
| G2 | Enforce role-based access control so that Group Leaders access only their own groups. |
| G3 | Ensure attendance data integrity through immutable historical records. |
| G4 | Reduce administrative overhead by automating attendance reports and statistics. |
| G5 | Maintain a complete audit trail of all administrator actions. |
| G6 | Support secure authentication for administrators and PIN-based login for leaders. |
| G7 | Enable flexible group and soldier management (CRUD, reassignment, etc.). |

---

## 3. Functional Requirements

### FR1 — Authentication & Authorization

| ID | Requirement |
|---|---|
| FR1.1 | The system shall provide a secure login page for Administrators using email/username and password. |
| FR1.2 | The system shall provide a PIN-based login page for Group Leaders using a 4-digit numeric PIN. |
| FR1.3 | The system shall enforce session timeout for both roles. |
| FR1.4 | The system shall prevent unauthorized access to any page via URL manipulation. |
| FR1.5 | The system shall allow Administrators to change any Group Leader's PIN. |

### FR2 — Group Management

| ID | Requirement |
|---|---|
| FR2.1 | The Administrator shall be able to create new groups with a unique name. |
| FR2.2 | The Administrator shall be able to edit the name of any existing group. |
| FR2.3 | The Administrator shall be able to delete a group only if it has no soldiers assigned. |
| FR2.4 | Deleting a group shall not delete attendance history of soldiers who were in that group. |

### FR3 — Leader Management

| ID | Requirement |
|---|---|
| FR3.1 | The Administrator shall be able to create Group Leaders with a name, group assignment, and initial PIN. |
| FR3.2 | The Administrator shall be able to edit any Group Leader's details. |
| FR3.3 | The Administrator shall be able to delete a Group Leader. |
| FR3.4 | The Administrator shall be able to reset or change any Group Leader's PIN at any time. |
| FR3.5 | No two leaders may be assigned to the same group simultaneously. |

### FR4 — Soldier Management

| ID | Requirement |
|---|---|
| FR4.1 | The Administrator shall be able to add soldiers with Military Number, Full Name, Battalion, Company, and Group. |
| FR4.2 | The Administrator shall be able to edit any soldier's details. |
| FR4.3 | The Administrator shall be able to delete a soldier. |
| FR4.4 | The Administrator shall be able to move a soldier from one group to another. |
| FR4.5 | Military Number must be unique across the system. |

### FR5 — Attendance Recording

| ID | Requirement |
|---|---|
| FR5.1 | The Group Leader shall be able to view all soldiers in his assigned group. |
| FR5.2 | The Group Leader shall be able to record attendance for the current day only. |
| FR5.3 | The Group Leader shall be able to mark a soldier as Present, Absent (Unjustified), or Absent (Justified). |
| FR5.4 | If Absent (Justified) is selected, a mandatory reason field must be provided. |
| FR5.5 | The Group Leader shall be able to modify attendance records for the current day only. |
| FR5.6 | Previous days' attendance shall be read-only for all users. |
| FR5.7 | The system shall enforce exactly one attendance session per soldier per day. |

### FR6 — Viewing & Reporting

| ID | Requirement |
|---|---|
| FR6.1 | The Administrator shall be able to view today's attendance across all groups. |
| FR6.2 | The Administrator shall be able to view attendance history with date-range filtering. |
| FR6.3 | The Administrator shall be able to view a statistics dashboard. |
| FR6.4 | The Group Leader shall be able to view a dashboard showing his group's status. |
| FR6.5 | The Group Leader shall be able to view attendance history for his group (read-only for past days). |

### FR7 — Audit Log

| ID | Requirement |
|---|---|
| FR7.1 | The system shall log all Administrator actions. |
| FR7.2 | Each audit log entry shall include: timestamp, Administrator identity, action type, affected entity, and details. |
| FR7.3 | The Administrator shall be able to view and search the audit log. |
| FR7.4 | Audit logs shall never be editable or deletable. |

### FR8 — Dashboard

| ID | Requirement |
|---|---|
| FR8.1 | Administrator dashboard shall display: Total Soldiers, Total Groups, Total Leaders, Today's Present Count, Today's Justified Absence, Today's Unjustified Absence, Completed Groups (100% attendance recorded), and Pending Groups. |
| FR8.2 | Group Leader dashboard shall display: Group Name, Total Soldiers in group, Recorded Soldiers (attendance entered), and Remaining Soldiers. |

---

## 4. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR1 | **Availability:** The system shall achieve 99.5% uptime during business hours (8:00 AM – 5:00 PM). |
| NFR2 | **Performance:** Attendance recording actions shall respond in under 2 seconds. Dashboard loads shall complete in under 3 seconds. |
| NFR3 | **Scalability:** The architecture must support up to 500 concurrent users without degradation. |
| NFR4 | **Security:** All communications shall be encrypted over HTTPS. Passwords shall be hashed with bcrypt. PINs shall be stored using a one-way hash. |
| NFR5 | **Usability:** The interface shall be usable on tablets and desktop screens. Navigation shall require no more than 3 clicks to reach any primary function. |
| NFR6 | **Data Integrity:** Attendance records shall never be physically deleted. Status changes on historical records shall be prohibited. |
| NFR7 | **Maintainability:** The codebase shall follow PEP 8 standards with documented modules. |
| NFR8 | **Reliability:** Attendance submissions shall be transactional — partial saves that lose data mid-session are unacceptable. |
| NFR9 | **Accessibility:** The frontend shall meet WCAG 2.1 Level AA standards. |

---

## 5. User Roles

### 5.1 Administrator (HR)

- Internal HR staff member.
- Full system configuration access.
- Can manage groups, leaders, and soldiers.
- Can view all attendance data and statistics.
- Can view and search audit logs.

### 5.2 Group Leader

- A military or team leader responsible for a single group.
- Authenticates via 4-digit PIN only.
- Has access strictly limited to his assigned group.
- Can record and modify attendance for the current day only.
- Can view historical attendance data (read-only).

---

## 6. Permissions Matrix

| Feature | Administrator | Group Leader |
|---|---|---|
| Login | Email/Password + Session | 4-digit PIN |
| View own profile | Yes | Yes |
| Create group | Yes | No |
| Edit group | Yes | No |
| Delete group | Yes | No |
| Create leader | Yes | No |
| Edit leader | Yes | No |
| Delete leader | Yes | No |
| Change any leader PIN | Yes | No |
| Add soldier | Yes | No |
| Edit soldier | Yes | No |
| Delete soldier | Yes | No |
| Move soldier between groups | Yes | No |
| View all soldiers | Yes | Own group only |
| Record attendance | No | Own group only |
| Modify today's attendance | No | Own group only |
| Modify past attendance | No | No |
| View today's attendance | All groups | Own group only |
| View attendance history | All groups | Own group only (read-only) |
| View statistics / dashboard | Full | Group-limited |
| View audit logs | Yes | No |
| Delete attendance records | No | No |

---

## 7. Business Rules

| Rule ID | Description |
|---|---|
| BR1 | Exactly **one** attendance session per soldier per day. Second submissions for the same soldier on the same day are treated as updates, not duplicates. |
| BR2 | Attendance is **editable only during the current calendar day**. Once the date changes (server time), the previous day's attendance becomes immutable. |
| BR3 | Attendance history must **never be physically deleted** from the database — this includes cascading deletes, row removal, or table truncation. |
| BR4 | If a soldier changes groups mid-day, that soldier's attendance record for that day remains under the **original group**. The new group assignment takes effect starting the next attendance day. |
| BR5 | When "Absent (Justified)" is selected, the **reason field is mandatory** and must contain non-whitespace text. |
| BR6 | A group may only be deleted if **zero soldiers** are currently assigned to it. |
| BR7 | A Group Leader may only be assigned to **one group** at a time. A group may have **at most one leader** at a time. |
| BR8 | Military Number is **unique** across all soldiers, including deleted soldiers (can't be reused). |
| BR9 | Only **Administrator actions** are logged. Group Leader actions (attendance recording) are stored as attendance records but are not audit log entries. |

---

## 8. Complete User Flows

### 8.1 Administrator — Full Workflow

#### 8.1.1 First-Time Login

1. Administrator navigates to login page.
2. Enters credentials (set up via seed script or initial setup).
3. System validates credentials and establishes a session.
4. System redirects to the Administrator Dashboard.
5. Dashboard loads with zero-state: Total Soldiers = 0, Total Groups = 0, etc.

#### 8.1.2 Create a Group

1. Administrator clicks "Groups" in navigation.
2. Clicks "Add Group".
3. Enters group name.
4. Clicks "Save".
5. System validates uniqueness of group name.
6. System creates group and logs "Group Created" in audit log.
7. Administrator sees the new group in the list.

#### 8.1.3 Create a Leader

1. Administrator clicks "Leaders" in navigation.
2. Clicks "Add Leader".
3. Enters leader name and selects a group from dropdown (only groups without a leader are shown).
4. System auto-generates or accepts a 4-digit PIN.
5. Clicks "Save".
6. System creates leader, hashes the PIN, and logs "Leader Created" in audit log.

#### 8.1.4 Add a Soldier

1. Administrator clicks "Soldiers" in navigation.
2. Clicks "Add Soldier".
3. Fills in: Military Number, Full Name, Battalion, Company, Group.
4. Clicks "Save".
5. System validates Military Number uniqueness and all required fields.
6. System creates soldier and logs "Soldier Added" in audit log.
7. Soldier appears in the group's roster.

#### 8.1.5 Move a Soldier Between Groups

1. Administrator navigates to Soldier list.
2. Finds target soldier and clicks "Move" / "Change Group".
3. Selects new group from dropdown.
4. System validates that target group exists.
5. System updates soldier's group assignment.
6. If move occurs on a day when attendance was already recorded, the system makes no change to today's attendance record. The new group applies from tomorrow.
7. System logs "Group Changed" in audit log.

#### 8.1.6 Change a Leader PIN

1. Administrator navigates to Leaders.
2. Clicks "Change PIN" on target leader.
3. Enters new 4-digit numeric PIN (or uses auto-generate).
4. Confirms PIN.
5. System hashes and updates the PIN.
6. System logs "Leader PIN Changed" in audit log.

#### 8.1.7 View Statistics Dashboard

1. Administrator clicks "Dashboard".
2. System queries:
   - COUNT(DISTINCT soldiers) → Total Soldiers
   - COUNT(DISTINCT groups) → Total Groups
   - COUNT(DISTINCT leaders) → Total Leaders
   - Attendance for today: Present count, Justified Absence count, Unjustified Absence count.
   - Groups where all soldiers have attendance recorded today → Completed Groups.
   - Groups with any soldier missing attendance → Pending Groups.
3. System renders dashboard with all metrics.

#### 8.1.8 View Audit Logs

1. Administrator clicks "Audit Logs".
2. System displays a paginated, filterable list of all administrator actions.
3. Filters available: date range, action type, administrator name.
4. Each entry shows: timestamp, admin name, action type, affected entity, details.

### 8.2 Group Leader — Full Workflow

#### 8.2.1 Login

1. Leader navigates to login page.
2. Selects "Leader Login" (or navigates to separate login form).
3. Enters 4-digit PIN.
4. System validates PIN against hashed store.
5. On success: system creates session scoped to that leader's group.
6. Leader is redirected to Leader Dashboard.

#### 8.2.2 Record Attendance

1. Leader views dashboard showing today's status.
2. Clicks "Record Attendance".
3. System displays list of all soldiers in the group.
4. For each soldier, the leader selects: Present / Absent (Unjustified) / Absent (Justified).
5. If Justified is selected, a text field for "Reason" appears and is required.
6. Leader may save progressively (partial save) or submit all at once.
7. On submit: system records/updates attendance for each soldier.
8. System redirects to dashboard where metrics update.

#### 8.2.3 Modify Today's Attendance

1. Leader navigates to attendance for today.
2. Existing records are displayed with current status pre-selected.
3. Leader changes any status or reason.
4. Saves.
5. System updates records (same-day edit allowed).
6. No audit log entry (leader actions are not logged).

#### 8.2.4 View Group History (Read-Only)

1. Leader clicks "Attendance History".
2. Calendar or date picker is shown.
3. Leader selects a date (defaults to today).
4. For any date other than today: all status fields are display-only, no edit controls.
5. For today: edit controls are available.

---

## 9. Use Cases

### UC-01: Administrator Login

| Field | Value |
|---|---|
| **Actor** | Administrator |
| **Precondition** | Administrator has valid credentials. |
| **Trigger** | Administrator navigates to login page. |
| **Main Flow** | 1. Admin enters username and password. 2. System validates. 3. Session created. 4. Redirected to dashboard. |
| **Alternative** | Invalid credentials → error message, retry. |
| **Postcondition** | Admin is authenticated and authorized. |

### UC-02: Group Leader PIN Login

| Field | Value |
|---|---|
| **Actor** | Group Leader |
| **Precondition** | Leader account exists and is active. |
| **Trigger** | Leader navigates to PIN login page. |
| **Main Flow** | 1. Leader enters 4-digit PIN. 2. System validates against hash. 3. Session created scoped to group. 4. Redirected to group dashboard. |
| **Alternative** | Invalid PIN → error message, max 5 attempts → temporary lockout. |
| **Postcondition** | Leader is authenticated and authorized only for own group. |

### UC-03: Record Attendance

| Field | Value |
|---|---|
| **Actor** | Group Leader |
| **Precondition** | Leader is authenticated. Date is within current calendar day (server time). |
| **Trigger** | Leader selects "Record Attendance". |
| **Main Flow** | 1. System loads soldiers in leader's group. 2. Leader marks each soldier Present/Absent types. 3. Provides reason if Justified. 4. Submits. 5. System validates and saves. |
| **Postcondition** | Attendance is recorded for the day. Dashboard metrics update. |

### UC-04: Modify Attendance (Same Day)

| Field | Value |
|---|---|
| **Actor** | Group Leader |
| **Precondition** | Attendance was already recorded today. |
| **Trigger** | Leader re-opens today's attendance. |
| **Main Flow** | 1. System displays today's records with current values pre-selected. 2. Leader changes status/reason. 3. Submits. 4. System updates records. |
| **Postcondition** | Today's attendance is updated. |

### UC-05: Move Soldier Between Groups

| Field | Value |
|---|---|
| **Actor** | Administrator |
| **Precondition** | Soldier and target group exist. |
| **Trigger** | Admin selects "Move" for a soldier. |
| **Main Flow** | 1. Admin selects target group. 2. System updates soldier's group. 3. If today's attendance exists, it remains under the old group. 4. Audit log entry created. |
| **Postcondition** | Soldier is reassigned. Attendance continuity is preserved. |

### UC-06: Delete Group

| Field | Value |
|---|---|
| **Actor** | Administrator |
| **Precondition** | Group has zero soldiers assigned. |
| **Trigger** | Admin clicks "Delete" on a group. |
| **Main Flow** | 1. System checks for assigned soldiers. 2. If zero, deletes group. 3. Audit log entry created. |
| **Alternative** | Group has soldiers → deletion blocked with message. |
| **Postcondition** | Group is removed from active configuration. Attendance records referencing this group (historical) are preserved. |

### UC-07: View Dashboard

| Field | Value |
|---|---|
| **Actor** | Administrator or Group Leader |
| **Precondition** | User is authenticated. |
| **Trigger** | User navigates to Dashboard. |
| **Main Flow** | 1. System aggregates data based on role. 2. Renders dashboard. |
| **Postcondition** | User sees role-appropriate statistics. |

---

## 10. Edge Cases

| ID | Edge Case | Expected Behavior |
|---|---|---|
| EC1 | Leader attempts to record attendance at 11:59 PM and submission crosses midnight. | The system must use server-side timestamps. If the database `INSERT`/`UPDATE` timestamp is 00:00:01 of the next day, the attendance belongs to the **next day**. Prevent the submission or warn the user. |
| EC2 | Soldier is deleted but has attendance history. | Attendance records must remain in the database. The soldier's name/info may be anonymized or preserved as a snapshot, but the record is never deleted. Display "Deleted Soldier" or the preserved name in history views. |
| EC3 | Two leaders attempt to record attendance for the same soldier (should not happen per BR7, but guard against it). | The system must prevent assignment of two leaders to the same group at the application layer and database layer. |
| EC4 | Administrator changes a soldier's group after attendance is recorded for the day. | The day's attendance remains under the old group. The new group applies starting the next attendance day. |
| EC5 | Date changes while a leader is in the middle of recording attendance. | On form submission, the system checks the current server date again. If the date has changed, reject the submission with a message asking the leader to re-enter attendance for the new day. |
| EC6 | Leader enters a PIN attempt with an exhausted account (lockout). | Return a generic "Account unavailable" message. Do not reveal whether the account exists or is locked. |
| EC7 | Browser back button after logout. | Session cookies/tokens must be invalidated on logout. Back button should redirect to login page. |
| EC8 | Concurrent admin edits same soldier. | Implement optimistic locking or last-write-wins with a warning. For v1, last-write-wins with an update timestamp is acceptable. |
| EC9 | Group name is changed after attendance records reference it. | Historical attendance records referencing the old group name should display the group name **at the time of attendance**. Consider storing a snapshot or joining via a stable group ID and resolving the name at display time. |
| EC10 | Military Number of a deleted soldier is re-entered. | Per BR8, Military Numbers are unique across all soldiers — including deleted. The system must reject the duplicate. |
| EC11 | PIN is 0000 (all zeros). | Valid 4-digit PIN. The system must accept it. |
| EC12 | Leader records attendance but the page refreshes mid-submit. | The submission should be transactional. Either all records are saved, or none. Use database transactions. |
| EC13 | A public holiday — no attendance expected. | The system should not force attendance recording. Dashboard may show groups as "Pending" but with a note that it's a holiday. Future enhancement: holiday calendar. |
| EC14 | Leader submits attendance for a future date. | Must be rejected. Attendance can only be recorded for today (server date). |

---

## 11. Validation Rules

| Field | Rules |
|---|---|
| **Administrator Email** | Valid email format. Maximum 255 characters. Unique in system. |
| **Administrator Password** | Minimum 8 characters. At least 1 uppercase, 1 lowercase, 1 digit. |
| **Group Name** | Required. Maximum 100 characters. Unique. Alphanumeric, spaces, hyphens, underscores allowed. |
| **Leader Name** | Required. Maximum 100 characters. |
| **Leader PIN** | Exactly 4 numeric digits. Must be re-entered for confirmation. |
| **Military Number** | Required. Maximum 50 characters. Unique across all soldiers (including deleted). |
| **Soldier Full Name** | Required. Maximum 200 characters. |
| **Battalion** | Required. Maximum 100 characters. |
| **Company** | Required. Maximum 100 characters. |
| **Group (soldier assignment)** | Must reference an existing group. Required. |
| **Attendance Status** | Must be one of: "Present", "Absent (Unjustified)", "Absent (Justified)". Required. |
| **Justification Reason** | Required only if status is "Absent (Justified)". Minimum 10 characters. Maximum 500 characters. |
| **Attendance Date** | Must be today's date (server timezone). Never in the future. |

---

## 12. Security Requirements

| ID | Requirement |
|---|---|
| SR1 | All data transmitted between client and server **must** use TLS 1.2+ (HTTPS). |
| SR2 | Passwords **must** be hashed using bcrypt with a minimum cost factor of 12. |
| SR3 | PINs **must** be hashed using bcrypt or a dedicated KDF (Argon2). PINs must never be stored in plaintext or encrypted (reversible). |
| SR4 | Session tokens **must** be cryptographically random, stored server-side or as HTTP-only secure cookies, with a maximum lifetime of 8 hours. |
| SR5 | Idle session timeout: 30 minutes. After 30 minutes of inactivity, the user must re-authenticate. |
| SR6 | PIN login rate limiting: maximum 5 failed attempts within 15 minutes → temporary lockout (15 minutes). |
| SR7 | Administrator login rate limiting: maximum 5 failed attempts within 15 minutes → temporary lockout (15 minutes). |
| SR8 | SQL injection prevention: **all** database queries must use parameterized queries (SQLAlchemy ORM queries satisfy this). |
| SR9 | Cross-Site Scripting (XSS) prevention: all user-generated content must be HTML-escaped on output. Jinja2 auto-escaping must remain enabled. |
| SR10 | Cross-Site Request Forgery (CSRF) protection: all state-changing requests (POST, PUT, DELETE) must include a CSRF token. |
| SR11 | Role-based access control must be enforced **server-side** for every route. Frontend hiding of controls is not sufficient. |
| SR12 | All security-sensitive actions (login, PIN change, admin actions) must be logged with timestamp and actor identity. |
| SR13 | The audit log must be append-only. No delete or update operations on audit_log table. |
| SR14 | Environment variables (DATABASE_URL, SECRET_KEY, etc.) must never be committed to version control. |
| SR15 | Server-side date/time must be used for all attendance date calculations. Client-side timestamps must not be trusted. |

---

## 13. Error Handling Strategy

### 13.1 User-Facing Errors

| Scenario | User Experience |
|---|---|
| Invalid credentials | Generic message: "Invalid username or password." (admin) / "Invalid PIN." (leader). |
| Duplicate Military Number | Inline error on the Military Number field: "This Military Number is already in use." |
| Group deletion with soldiers | Blocked with message: "Cannot delete group — X soldier(s) are still assigned. Move or remove them first." |
| Attendance submission after midnight | Toast/alert: "Attendance can only be recorded for the current day. The date has changed." |
| Missing justification reason | Inline validation on the reason field: "A reason is required when marking as Justified Absence." |
| PIN too long/short | Inline validation: "PIN must be exactly 4 digits." |
| Session expired | Redirect to login page with message: "Your session has expired. Please log in again." |
| Rate limit triggered | "Too many attempts. Please try again in 15 minutes." |

### 13.2 Technical Errors

| Scenario | Handling |
|---|---|
| Database connection failure | Log the error server-side. Return a generic "Service unavailable. Please try again later." page. Do not expose stack traces. |
| Unexpected server error | Log full traceback server-side. Return a generic 500 error page. Developer must review logs. |
| 404 Not Found | Custom 404 page with navigation links. |
| CSRF token mismatch | Log as potential CSRF attack. Return 400 with "Request could not be validated." |
| Request timeout (slow DB) | Return 503. Log query for performance analysis. |

### 13.3 Logging & Monitoring

- All errors must be logged server-side with timestamp, request path, user ID (if authenticated), and error message.
- Logs must be rotated daily and retained for 90 days.
- Critical errors (auth failures, DB outages, CSRF mismatches) should be flagged for monitoring.

---

## 14. System Constraints

| ID | Constraint |
|---|---|
| SC1 | **Database:** PostgreSQL 15+ hosted on Supabase. Max 500 concurrent connections (Supabase Pro plan limit). |
| SC2 | **Backend:** Flask application on Render free/paid tier. Stateless — session data must be stored in a shared cookie or Redis-backed session store. Render free tier spins down after inactivity (consider paid tier for production). |
| SC3 | **Frontend:** No JavaScript framework compilation step. Only Alpine.js for interactivity, Tailwind CSS via CDN or pre-built. No Node.js build step on the server. |
| SC4 | **Attendance Date Boundary:** Server timezone must be explicitly configured and documented. All attendance logic relies on the server's calendar date. |
| SC5 | **Storage:** Supabase storage is not required for v1 — all data lives in PostgreSQL. |
| SC6 | **No mobile app:** The system is web-only but must be tablet-responsive. |
| SC7 | **Authentication:** No SSO, no OAuth, no third-party identity provider for v1. |

---

## 15. Risks

| Risk ID | Description | Severity | Mitigation |
|---|---|---|---|
| R1 | **Render free tier cold start** — The backend may take 15–30 seconds to spin up after inactivity. | High | Use Render's paid tier ($7+/mo) for production to keep the service warm. Alternatively, implement a cron-based pinger. |
| R2 | **Supabase connection limits** — Free plan allows 15 connections; even the Pro plan only allows 500. If concurrent users grow, connections may be exhausted. | Medium | Implement connection pooling (PgBouncer) via Supabase's built-in pooler. Use SQLAlchemy's connection pooling with conservative limits. |
| R3 | **Clock skew / timezone confusion** — If server and database use different timezones, attendance date boundaries may be inconsistent. | High | Explicitly set server timezone to a single zone (e.g., UTC or the organization's local time). Store all timestamps in UTC and convert at display time. |
| R4 | **Leader PIN brute force** — Short 4-digit PIN (10,000 combinations) is vulnerable to brute force. | High | Rate limiting (5 attempts / 15 min), account lockout, and optional CAPTCHA after 2 failed attempts. |
| R5 | **Data loss due to lack of backups** — Supabase provides automated backups on paid plans. Free plan has no backup guarantee. | High | Ensure the Supabase plan includes daily backups. Also implement an export-to-CSV feature as a manual backup mechanism. |
| R6 | **Single point of failure** — The system depends on Render (backend) and Supabase (database). If either goes down, the system is unavailable. | Medium | Acceptable for v1. Future: multi-region or fallback. |
| R7 | **Browser compatibility** — Alpine.js requires a modern browser. Legacy browser (IE11) support is absent. | Low | Document supported browsers. IE11 is not supported. |

---

## 16. Future Scalability Notes

These are forward-looking considerations. They are **out of scope** for v1 but should influence architectural decisions today.

1. **Multi-brigade / multi-org support** — If the system is adopted by multiple independent organizations, a tenant model will be needed. Plan for a `tenant_id` column on major tables even if unused in v1 (nullable, default single tenant).

2. **Biometric / RFID integration** — Future attendance methods (fingerprint, NFC card). The attendance recording module should use the Strategy pattern so a new "AttendanceMethod" can be injected without rewriting the core.

3. **Export & Reporting engine** — CSV, PDF, Excel reports. Build the statistics dashboard queries as reusable SQL views or materialized views from the start.

4. **Notification system** — Email/SMS alerts for leaders who haven't recorded attendance by a cutoff time. Store leader contact information from v1 even if unused.

5. **Holiday calendar** — Pre-configured non-attendance days. The dashboard should respect holidays when computing "Pending Groups."

6. **Multi-language support** — Use Flask-Babel with `.po` files from the start, even if only one language is initially supported.

7. **Read-only replicas** — If the database becomes a bottleneck, Supabase read replicas can offload dashboard and history queries.

8. **API for external integration** — If another system needs to consume attendance data, a REST API with API key authentication would be needed. Design the internal service layer with this in mind.

---

## 17. Project Scope

### In Scope

- Web-based attendance management system for internal HR use.
- Two user roles: Administrator (HR) and Group Leader.
- Full CRUD for groups, leaders, and soldiers.
- PIN-based authentication for leaders. Email/password for administrators.
- Daily attendance recording with three states (Present, Absent Unjustified, Absent Justified).
- Mandatory reason for justified absences.
- Same-day attendance editing.
- Previous-day attendance is read-only.
- Soldier group reassignment with attendance continuity rules.
- Administrator dashboard with 8 key metrics.
- Group Leader dashboard with 4 key metrics.
- Audit log for administrator actions.
- Deployment: Flask backend on Render, PostgreSQL on Supabase.
- Frontend: HTML, Tailwind CSS, Alpine.js.

### Out of Scope

- Mobile native applications (iOS/Android).
- Biometric or RFID-based attendance.
- Email or SMS notifications.
- Multi-tenant / multi-organization support.
- SSO, OAuth, or third-party identity providers.
- PDF/CSV/Excel export (can be added in next iteration).
- Holiday calendar management.
- Leave management system (sick leave, vacation).
- Payroll integration.
- Real-time (WebSocket) attendance updates.
- Offline attendance recording.
- Bulk CSV import of soldiers (can be added in next iteration).
- API for third-party integration.
- Self-service soldier portal (soldiers viewing own attendance).
- Automated backup configuration (relies on Supabase).
- Performance load testing suite.
- Docker containerization (can be added but not required).

---

## 18. Development Recommendations

### 18.1 Architecture

- Follow **Repository/Service pattern** in Flask: routes → service layer → repository layer → ORM models. This keeps business logic testable and independent of Flask request context.
- Use **Flask Blueprints** to organize modules: `auth`, `groups`, `leaders`, `soldiers`, `attendance`, `dashboard`, `audit`.
- Use **Alembic** for database migrations (standard with SQLAlchemy Flask apps).
- Store configuration (DB URL, secret key, timezone) in environment variables, loaded via `python-dotenv`.

### 18.2 Database

- Use **UUID primary keys** for all tables to avoid sequential ID guessing and simplify future sharding.
- Use **UTC timestamps** (TIMESTAMPTZ) everywhere. Convert to local timezone only at display.
- Create **partial unique index** on attendance: `(soldier_id, attendance_date)` to enforce one attendance per soldier per day.
- Add a **deleted_at** (soft delete) column for soldiers so the uniqueness constraint on Military Number spans all records. Or, if hard-deleting, enforce uniqueness at application level.

### 18.3 Security First

- Apply the **Principle of Least Privilege**: Group Leader routes must check at every endpoint that the leader's group matches the requested resource.
- Use `@login_required` and `@role_required` decorators.
- Never trust the client for group ID — always derive it from the session for leader operations.
- Use **Flask-Talisman** for security headers (HSTS, X-Content-Type-Options, X-Frame-Options).

### 18.4 Testing Strategy

- **Unit tests:** Service layer (business logic, validation rules).
- **Integration tests:** Repository layer (database queries, transactions).
- **E2E tests:** Critical user flows (login, record attendance, change group).
- Data integrity tests: Ensure attendance cannot be recorded for past/future dates, ensure group change doesn't alter current day's attendance.
- At minimum, achieve 80% code coverage on the service layer.

### 18.5 Development Phases

- **Phase 1 (Days 1-3):** Set up project skeleton, database models, migrations, authentication (both roles), basic routing.
- **Phase 2 (Days 4-7):** Group, Leader, Soldier CRUD with validation and audit logging.
- **Phase 3 (Days 8-11):** Attendance recording, editing, read-only history, group move logic.
- **Phase 4 (Days 12-13):** Dashboards (admin + leader), statistics queries.
- **Phase 5 (Days 14-15):** UI polish, error handling, edge case hardening, deployment configuration.
- **Phase 6 (Days 16-18):** Testing, bug fixes, security review, documentation.
- **Total estimated timeline:** 18 working days for a single developer.

### 18.6 Code Review Checklist

Before merging any pull request, verify:

- [ ] No hardcoded secrets or connection strings.
- [ ] Every route has server-side authorization check (not just frontend).
- [ ] PIN is never returned in any API response.
- [ ] Attendance date boundary logic is correct (server timezone).
- [ ] All user input is validated and escaped.
- [ ] CSRF token is present on all state-changing forms.
- [ ] Audit log entry is created for all administrator actions.
- [ ] Database migrations are reversible (up and down defined).
- [ ] No N+1 query problems in dashboard or attendance views.
- [ ] Error pages do not leak stack traces.

### 18.7 Technology Versions (Recommended)

| Component | Version / Choice |
|---|---|
| Python | 3.11+ |
| Flask | 3.0.x |
| SQLAlchemy | 2.0.x |
| Alembic | 1.13+ |
| Flask-Login | 0.6.x |
| WTForms | 3.1+ |
| PostgreSQL | 15+ (Supabase) |
| Tailwind CSS | 3.4+ (CDN) |
| Alpine.js | 3.14+ (CDN) |
| Render | Paid web service (not free) |
| Supabase | Pro plan (or Free for development) |

---

*End of Document*
