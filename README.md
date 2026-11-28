# Secure Online Feedback System (Campus Voice)

A secure web application designed for colleges and universities where registered students/users can submit campus feedback and administrators can review, filter, and moderate feedback submissions.

---

## 1. System Architecture & Roles

### **User Role**
* **Registration**: Register with Full Name, Email, and strong Password.
* **Authentication**: Secure login with brute-force rate limiting and idle session tracking.
* **Feedback Submission**: Submit category-tagged feedback (Academics, Faculty, Facilities, Hostel, Library, Other) with strict length validation (10–500 characters).
* **View Personal Feedback**: Query strictly scoped to `user_id = session['uid']` (users can never view submissions belonging to others).

### **Admin Role**
* **Authentication**: Dedicated admin credentials (`admin@college.edu`).
* **View All Feedback**: View all campus feedback submissions across users with author details and timestamps, with category filtering.
* **Delete Inappropriate Feedback**: Permanently delete inappropriate feedback with CSRF confirmation.
* **Audit Trail**: Every administrative operation is recorded to `logs/admin_audit.log`.

---

## 2. Security Requirements & Implementation Matrix

| Security Requirement | Implementation Details |
| :--- | :--- |
| **Validate Name and Email** | Server-side validation via strict regex (`NAME_REGEX`: 2–60 chars, letters/hyphen/period/apostrophe; `EMAIL_REGEX`: RFC-compliant format, max 120 chars). Input normalized and trimmed. |
| **Limit Feedback Length** | Enforced between 10 and 500 characters on both backend (`validate_feedback`) and frontend (`minlength="10" maxlength="500"` + live character counter). |
| **Reject Suspicious Input** | Comprehensive pattern scanner (`is_suspicious_input`) detects XSS payloads (`<script>`, event handlers `onload=`, `onerror=`), SQLi tokens (`UNION SELECT`, `DROP TABLE`, quotes + booleans `' OR '1'='1`), null bytes (`\x00`), and path traversal. Rejects request and logs security alert. |
| **Role-Based Authorization (RBAC)** | Route-level `@login_required(role=...)` decorator. Non-admins attempting to access administrative routes (`/admin`, `/admin/delete/<id>`) are blocked with HTTP 403 Forbidden and logged as `RBAC_VIOLATION`. |
| **Hash Passwords** | Salted cryptographic hashes (`scrypt` / `PBKDF2-HMAC-SHA256`) generated via `werkzeug.security.generate_password_hash`. Plaintext passwords are never stored in the database or written to logs. |
| **Parameterized SQL** | 100% of database queries use parameterized SQL prepared statements (`?` placeholders). No string interpolation, concatenation, or f-strings. |
| **Session Timeout** | Idle session expiration enforced at 15 minutes (`IDLE_TIMEOUT_SECONDS = 900`). Expired sessions are cleared and redirected to login. Cookies configured with `HttpOnly=True`, `SameSite='Lax'`, and `Secure`. Session fixation prevention on login. |
| **Log Administrative Operations** | Dedicated rotating log (`logs/admin_audit.log`) records Admin Login, Admin Logout, Admin Feedback View/Filter, Admin Feedback Deletion (with snippet & author ID), and RBAC access violations. |
| **Display Generic Error Messages** | Production error handler catches all unhandled exceptions and database errors, displaying only:<br>**Unable to process your request.**<br>**Please try again later.**<br>Never leaks database schema, server hostnames, port numbers, or stack traces (e.g., `Table feedback does not exist at localhost:3306`). Full tracebacks are safely written to `logs/error.log`. |

---

## 3. Directory Structure

```
feedback-app/
├── app.py                            # Core Flask application, security guards, routes, and DB lifecycle
├── security.py                       # Validation logic, regex patterns, suspicious input filter, rate limiting
├── feedback.db                       # SQLite database with foreign key constraints
├── requirements.txt                  # Python dependencies (Flask, pytest)
├── README.md                         # Architecture and security documentation
├── logs/
│   ├── admin_audit.log               # Audit log for all administrative operations
│   ├── error.log                     # Error log for server exceptions and security alerts
│   └── .secret_key                   # Securely generated cryptographic session key
├── templates/
│   ├── base.html                     # Base layout with CSP headers, navigation, CSRF token injection
│   ├── index.html                    # Public landing page
│   ├── login.html                    # Secure login form with CSRF protection
│   ├── register.html                 # Registration form with input validation
│   ├── dashboard.html                # User dashboard: feedback submission & personal history
│   ├── admin.html                    # Admin dashboard: view all, filter, and delete feedback
│   └── error.html                    # Generic error template ("Unable to process your request.")
├── static/
│   ├── style.css                     # Responsive CSS styling with dark/light mode support
│   └── app.js                        # Client-side validation, live character counter, delete confirmation
└── tests/
    ├── __init__.py
    └── test_security_and_functional.py  # 16 automated tests covering all requirements
```

---

## 4. Setup & Running the Application

### **Prerequisites**
* Python 3.10+ installed

### **Installation**
```bash
# Install dependencies
pip install -r requirements.txt
```

### **Run Application**
```bash
python app.py
```
Open your browser and visit: `http://127.0.0.1:5000`

### **Default Administrator Credentials**
* **Email:** `admin@college.edu`
* **Password:** `Admin@College2026!`

To reset or customize the administrator password via CLI:
```bash
python app.py --reset-admin <NewPassword>
```
Or set the environment variable prior to running:
```bash
set ADMIN_PASSWORD=MyCustomAdminPassword123!
python app.py
```

---

## 5. Running Automated Tests

A comprehensive suite of 16 automated security and functional tests is provided. Run using:

```bash
python -m pytest -v
```

### **Test Suite Coverage:**
1. `test_validate_name`: Validates valid, too short, too long, numeric, and script names.
2. `test_validate_email`: Validates correct RFC format, domain, and length limits.
3. `test_validate_password`: Enforces minimum 8 characters, letters, and numbers.
4. `test_validate_feedback_length`: Enforces 10–500 character boundaries and valid categories.
5. `test_suspicious_input_detection`: Validates rejection of XSS vectors, SQL injection tokens, null bytes, and path traversal.
6. `test_user_registration_success`: Tests successful user creation and confirms password is encrypted as salted hash.
7. `test_registration_rejects_duplicate_email_without_leaking_schema`: Tests duplicate email handling without leaking database constraint details.
8. `test_registration_rejects_suspicious_input`: Rejects malicious registration input.
9. `test_user_submit_and_view_own_feedback`: Confirms user can submit feedback and only view their own submissions.
10. `test_feedback_submission_rejects_suspicious_script`: Confirms XSS scripts in feedback messages are rejected.
11. `test_admin_login_and_view_all_feedback_with_audit_log`: Verifies admin can view all feedback and verifies `ADMIN_LOGIN` and `ADMIN_VIEW_FEEDBACK` entries in `admin_audit.log`.
12. `test_admin_delete_inappropriate_feedback`: Verifies admin deletion with parameterized SQL and `ADMIN_DELETE_FEEDBACK` entry in audit log.
13. `test_rbac_unauthenticated_access_redirects_to_login`: Verifies protected endpoints redirect unauthenticated users to login.
14. `test_rbac_user_denied_admin_access_with_403`: Verifies regular users receive HTTP 403 on admin endpoints and logs `RBAC_VIOLATION`.
15. `test_session_inactivity_timeout`: Verifies that exceeding 15 minutes of inactivity clears the session and redirects to login.
16. `test_generic_error_message_on_database_error`: Simulates a database failure (e.g. `Table feedback does not exist at localhost:3306`), verifies HTTP 500 displays "Unable to process your request. Please try again later.", verifies zero schema leakage, and confirms detailed exception is written to `logs/error.log`.

---

## 6. Author Details
* **Student Name:** Shubham Dey
* **Roll Number:** 2301420012
* **Program / Branch:** B.Tech CSE (Data Science)
* **GitHub Repository:** [deyshubham313/Feedback](https://github.com/deyshubham313/Feedback)

