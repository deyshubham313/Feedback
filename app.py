"""
Secure Online Feedback System - Campus Voice
Flask application adhering to strict security requirements:
- Input validation (Name, Email, Password, Feedback Length)
- Suspicious input rejection (XSS, SQLi, null bytes, traversal)
- Role-based authorization (User vs Admin RBAC)
- Password hashing using salted scrypt/PBKDF2
- Parameterized SQL queries (prepared statements only)
- Inactivity session timeout (15 minutes idle timeout)
- Comprehensive administrative audit logging
- Generic error messages with detailed server-side error logging
"""

import logging
import os
import secrets
import sqlite3
import sys
import time
from datetime import timedelta
from functools import wraps
from logging.handlers import RotatingFileHandler

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from security import (
    ALLOWED_CATEGORIES,
    MAX_FEEDBACK_LENGTH,
    MIN_FEEDBACK_LENGTH,
    clean_input,
    clear_failed_attempts,
    constant_time_compare,
    generate_csrf_token,
    is_rate_limited,
    is_suspicious_input,
    normalize_newlines,
    record_failed_attempt,
    validate_email,
    validate_feedback,
    validate_name,
    validate_password,
)

# -----------------------------------------------------------------------------
# Configuration & Constants
# -----------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGS_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

DB_PATH = os.path.join(BASE_DIR, "feedback.db")
IDLE_TIMEOUT_SECONDS = 15 * 60  # 15 minutes of inactivity

DEFAULT_ADMIN_EMAIL = "admin@college.edu"
DEFAULT_ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@College2026!")

# -----------------------------------------------------------------------------
# Logging Setup
# -----------------------------------------------------------------------------

def setup_logger(name: str, log_filename: str, level=logging.INFO) -> logging.Logger:
    """Create a rotating file logger for errors or administrative audit trails."""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid duplicate handlers on reload
    if not logger.handlers:
        file_path = os.path.join(LOGS_DIR, log_filename)
        handler = RotatingFileHandler(
            file_path, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
        )
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.propagate = False
    
    return logger

# Error logger for exceptions, failed logins, and security alerts
error_logger = setup_logger("error_logger", "error.log", level=logging.WARNING)

# Audit logger strictly for tracking administrative operations
audit_logger = setup_logger("admin_audit_logger", "admin_audit.log", level=logging.INFO)

# -----------------------------------------------------------------------------
# Flask Application Setup
# -----------------------------------------------------------------------------

def get_secret_key() -> str:
    """Load or generate a persistent secret key for session signing."""
    env_secret = os.environ.get("SECRET_KEY")
    if env_secret:
        return env_secret
    
    key_path = os.path.join(LOGS_DIR, ".secret_key")
    if os.path.exists(key_path):
        with open(key_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    
    new_secret = secrets.token_hex(32)
    with open(key_path, "w", encoding="utf-8") as f:
        f.write(new_secret)
    return new_secret

app = Flask(__name__)
app.config.update(
    SECRET_KEY=get_secret_key(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("HTTPS") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(seconds=IDLE_TIMEOUT_SECONDS),
    MAX_CONTENT_LENGTH=16 * 1024,  # Limit request body to 16KB to prevent DoS
)

# -----------------------------------------------------------------------------
# Database Management (Parameterized Queries Only)
# -----------------------------------------------------------------------------

def get_db() -> sqlite3.Connection:
    """Retrieve or create SQLite connection for the active request context."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        # Enable foreign key support
        g.db.execute("PRAGMA foreign_keys = ON;")
    return g.db

@app.teardown_appcontext
def close_db(exception=None):
    """Close the database connection when request context ends."""
    db_conn = g.pop("db", None)
    if db_conn is not None:
        db_conn.close()

def init_db(force_admin_password: str = None):
    """Initialize database schema and seed default administrator if absent."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    
    # Create tables with constraints
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'admin')),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        category TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Check for admin account existence
    admin = conn.execute("SELECT id, email FROM users WHERE role = 'admin'").fetchone()
    
    if not admin:
        admin_pw = force_admin_password or DEFAULT_ADMIN_PASSWORD
        hashed = generate_password_hash(admin_pw)
        conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
            ("College Administrator", DEFAULT_ADMIN_EMAIL, hashed),
        )
        conn.commit()
        audit_logger.info(
            "ADMIN_ACCOUNT_INITIALIZED | email=%s | message='Administrator account seeded.'",
            DEFAULT_ADMIN_EMAIL,
        )
        print(f"\n[INIT] Admin account seeded: {DEFAULT_ADMIN_EMAIL} (Password: {admin_pw})\n")
    elif force_admin_password:
        hashed = generate_password_hash(force_admin_password)
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE email = ?",
            (hashed, admin["email"]),
        )
        conn.commit()
        audit_logger.info(
            "ADMIN_PASSWORD_RESET | email=%s | message='Administrator password reset via CLI/ENV.'",
            admin["email"],
        )
        print(f"\n[INIT] Admin password updated for: {admin['email']}\n")
        
    conn.close()

# -----------------------------------------------------------------------------
# Security Middlewares & Guards
# -----------------------------------------------------------------------------

@app.before_request
def enforce_security_policies():
    """Enforce session timeout (idle 15m) and CSRF token validation on POST requests."""
    # 1. Idle Session Timeout
    if "uid" in session:
        now = time.time()
        last_active = session.get("last_active", 0)
        
        if now - last_active > IDLE_TIMEOUT_SECONDS:
            user_id = session.get("uid")
            user_role = session.get("role")
            session.clear()
            
            if user_role == "admin":
                audit_logger.info(
                    "ADMIN_SESSION_TIMEOUT | admin_id=%s | ip=%s | message='Idle timeout triggered'",
                    user_id,
                    request.remote_addr,
                )
            
            flash("Your session expired after 15 minutes of inactivity. Please sign in again.", "info")
            return redirect(url_for("login"))
        
        session["last_active"] = now
        session.permanent = True

    # 2. CSRF Protection on State-Changing HTTP Methods
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        session_token = session.get("csrf_token")
        submitted_token = request.form.get("csrf_token")
        
        if not session_token or not constant_time_compare(session_token, submitted_token):
            error_logger.warning(
                "CSRF_VALIDATION_FAILED | ip=%s | path=%s | user_id=%s",
                request.remote_addr,
                request.path,
                session.get("uid", "anonymous"),
            )
            abort(400)

@app.after_request
def set_security_headers(response):
    """Apply strict defense-in-depth HTTP security headers."""
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "style-src 'self' https://fonts.googleapis.com; "
        "font-src https://fonts.gstatic.com; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response

@app.context_processor
def inject_template_globals():
    """Ensure CSRF token and auth context are available in templates."""
    if "csrf_token" not in session:
        session["csrf_token"] = generate_csrf_token()
        
    return dict(
        csrf_token=session["csrf_token"],
        me=session.get("name"),
        role=session.get("role"),
        categories=ALLOWED_CATEGORIES,
        max_len=MAX_FEEDBACK_LENGTH,
    )

# -----------------------------------------------------------------------------
# Role-Based Authorization Decorator (RBAC)
# -----------------------------------------------------------------------------

def login_required(role: str = None):
    """
    Decorator for route authorization.
    Verifies authentication and enforces role checks (User vs Admin).
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "uid" not in session:
                flash("Please sign in to access this page.", "info")
                return redirect(url_for("login"))
            
            user_role = session.get("role")
            
            # If an admin accesses user-only dashboard, redirect them to admin view
            if role == "user" and user_role == "admin":
                return redirect(url_for("admin"))
            
            # Strict role enforcement
            if role and user_role != role:
                audit_logger.warning(
                    "RBAC_VIOLATION | user_id=%s | role=%s | required_role=%s | path=%s | ip=%s",
                    session.get("uid"),
                    user_role,
                    role,
                    request.path,
                    request.remote_addr,
                )
                abort(403)
                
            return fn(*args, **kwargs)
        return wrapper
    return decorator

# -----------------------------------------------------------------------------
# Public & Authentication Routes
# -----------------------------------------------------------------------------

@app.route("/")
def index():
    """Public home landing page."""
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    """User account registration with strict input validation and password hashing."""
    if request.method == "POST":
        name = clean_input(request.form.get("name"))
        email = clean_input(request.form.get("email")).lower()
        password = request.form.get("password", "")
        
        errors = []
        
        # 1. Validate Name
        is_name_valid, name_err = validate_name(name)
        if not is_name_valid:
            errors.append(name_err)
            
        # 2. Validate Email
        is_email_valid, email_err = validate_email(email)
        if not is_email_valid:
            errors.append(email_err)
            
        # 3. Validate Password Strength
        is_pw_valid, pw_err = validate_password(password)
        if not is_pw_valid:
            errors.append(pw_err)
            
        # 4. Reject Suspicious Inputs
        if is_suspicious_input(name, email):
            error_logger.warning(
                "SUSPICIOUS_REGISTRATION_ATTEMPT | ip=%s | name=%r | email=%r",
                request.remote_addr,
                name[:50],
                email[:50],
            )
            errors = ["Your registration details contain invalid or restricted patterns."]

        if not errors:
            try:
                # Hash password securely using salt
                password_hash = generate_password_hash(password)
                
                # Parameterized SQL query
                db = get_db()
                db.execute(
                    "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'user')",
                    (name, email, password_hash),
                )
                db.commit()
                
                flash("Account registered successfully! You may now sign in.", "ok")
                return redirect(url_for("login"))
                
            except sqlite3.IntegrityError:
                # Generic message to avoid account enumeration / DB schema leaks
                errors.append("We were unable to create an account with these details.")
            except Exception as e:
                # Log full error to logs/error.log and return generic 500
                error_logger.exception("REGISTRATION_DB_ERROR | ip=%s", request.remote_addr)
                abort(500)

        for err in errors:
            flash(err, "err")
            
        return render_template("register.html", name=name, email=email), 400 if errors else 200

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    """User & Administrator login with brute force protection and session initialization."""
    if request.method == "POST":
        email = clean_input(request.form.get("email")).lower()
        password = request.form.get("password", "")
        throttle_key = f"{request.remote_addr}|{email}"
        
        # Brute Force Rate Limiting
        if is_rate_limited(throttle_key):
            error_logger.warning(
                "LOGIN_RATE_LIMITED | ip=%s | email=%s", request.remote_addr, email[:120]
            )
            flash("Too many failed login attempts. Please wait 5 minutes before trying again.", "err")
            return render_template("login.html", email=email), 429
        
        # Reject suspicious input in credentials
        if is_suspicious_input(email):
            record_failed_attempt(throttle_key)
            error_logger.warning(
                "SUSPICIOUS_LOGIN_INPUT | ip=%s | email=%r", request.remote_addr, email[:100]
            )
            flash("Invalid email or password.", "err")
            return render_template("login.html", email=email), 401

        # Parameterized SQL query to look up user
        user = None
        try:
            user = get_db().execute(
                "SELECT id, name, email, password_hash, role FROM users WHERE email = ?",
                (email,),
            ).fetchone()
        except Exception:
            error_logger.exception("LOGIN_LOOKUP_DB_ERROR | ip=%s", request.remote_addr)
            abort(500)

        # Verify hashed password
        if user and check_password_hash(user["password_hash"], password):
            clear_failed_attempts(throttle_key)
            
            # Prevent session fixation by resetting session
            session.clear()
            session["uid"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            session["last_active"] = time.time()
            session["csrf_token"] = generate_csrf_token()
            session.permanent = True
            
            # Log important administrative operations
            if user["role"] == "admin":
                audit_logger.info(
                    "ADMIN_LOGIN | admin_id=%s | email=%s | ip=%s",
                    user["id"],
                    user["email"],
                    request.remote_addr,
                )
                return redirect(url_for("admin"))
            
            return redirect(url_for("dashboard"))

        # On authentication failure
        record_failed_attempt(throttle_key)
        error_logger.warning(
            "FAILED_LOGIN_ATTEMPT | ip=%s | email=%r", request.remote_addr, email[:120]
        )
        flash("Invalid email or password.", "err")
        return render_template("login.html", email=email), 401

    return render_template("login.html")

@app.route("/logout", methods=["POST"])
def logout():
    """Secure logout, clearing session and recording admin logout in audit trail."""
    user_id = session.get("uid")
    user_role = session.get("role")
    
    if user_role == "admin":
        audit_logger.info(
            "ADMIN_LOGOUT | admin_id=%s | ip=%s", user_id, request.remote_addr
        )
        
    session.clear()
    flash("You have been signed out.", "ok")
    return redirect(url_for("index"))

# -----------------------------------------------------------------------------
# User Role Operations
# -----------------------------------------------------------------------------

@app.route("/dashboard")
@login_required(role="user")
def dashboard():
    """User dashboard: displays user's own submitted feedback."""
    user_id = session["uid"]
    try:
        # Parameterized SQL query: user can ONLY see their own feedback
        feedback_rows = get_db().execute(
            "SELECT id, category, message, created_at FROM feedback WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        return render_template("dashboard.html", items=feedback_rows)
    except Exception:
        error_logger.exception("DASHBOARD_QUERY_ERROR | user_id=%s", user_id)
        abort(500)

@app.route("/feedback", methods=["POST"])
@login_required(role="user")
def submit_feedback():
    """Submit new feedback with length limiting and suspicious input filtering."""
    category = clean_input(request.form.get("category"))
    raw_message = request.form.get("message", "")
    message = normalize_newlines(raw_message)
    user_id = session["uid"]
    
    # Validate feedback input
    is_valid, err_msg = validate_feedback(category, message)
    if not is_valid:
        if is_suspicious_input(message):
            error_logger.warning(
                "SUSPICIOUS_FEEDBACK_REJECTED | user_id=%s | ip=%s",
                user_id,
                request.remote_addr,
            )
        flash(err_msg, "err")
        return redirect(url_for("dashboard"))
    
    try:
        # Parameterized SQL query to insert feedback
        db = get_db()
        db.execute(
            "INSERT INTO feedback (user_id, category, message) VALUES (?, ?, ?)",
            (user_id, category, message),
        )
        db.commit()
        flash("Thank you! Your feedback has been submitted.", "ok")
    except Exception:
        error_logger.exception("SUBMIT_FEEDBACK_DB_ERROR | user_id=%s", user_id)
        abort(500)
        
    return redirect(url_for("dashboard"))

# -----------------------------------------------------------------------------
# Administrator Operations (Audit Logged)
# -----------------------------------------------------------------------------

@app.route("/admin")
@login_required(role="admin")
def admin():
    """Administrator dashboard: view all feedback submitted across the college."""
    admin_id = session["uid"]
    category_filter = clean_input(request.args.get("category"))
    
    try:
        # Parameterized SQL query: join feedback with users for administrative review
        if category_filter in ALLOWED_CATEGORIES:
            feedback_rows = get_db().execute(
                "SELECT f.id, f.category, f.message, f.created_at, u.name, u.email "
                "FROM feedback f JOIN users u ON u.id = f.user_id "
                "WHERE f.category = ? ORDER BY f.id DESC",
                (category_filter,),
            ).fetchall()
        else:
            category_filter = ""
            feedback_rows = get_db().execute(
                "SELECT f.id, f.category, f.message, f.created_at, u.name, u.email "
                "FROM feedback f JOIN users u ON u.id = f.user_id "
                "ORDER BY f.id DESC"
            ).fetchall()
            
        # Log important administrative operation: viewing all feedback
        audit_logger.info(
            "ADMIN_VIEW_FEEDBACK | admin_id=%s | filter=%s | records_viewed=%d | ip=%s",
            admin_id,
            category_filter or "ALL",
            len(feedback_rows),
            request.remote_addr,
        )
        
        return render_template("admin.html", items=feedback_rows, active=category_filter)
    except Exception:
        error_logger.exception("ADMIN_VIEW_DB_ERROR | admin_id=%s", admin_id)
        abort(500)

@app.route("/admin/delete/<int:fid>", methods=["POST"])
@login_required(role="admin")
def delete_feedback(fid: int):
    """Administrator action: delete inappropriate feedback (Audit Logged)."""
    admin_id = session["uid"]
    db = get_db()
    
    try:
        # Parameterized query to retrieve target feedback details before deletion
        target_feedback = db.execute(
            "SELECT id, user_id, category, message FROM feedback WHERE id = ?",
            (fid,),
        ).fetchone()
        
        if target_feedback:
            # Parameterized SQL query to delete inappropriate feedback
            cursor = db.execute("DELETE FROM feedback WHERE id = ?", (fid,))
            db.commit()
            
            # Log important administrative operation: deletion with context
            msg_snippet = target_feedback["message"][:40].replace("\n", " ")
            audit_logger.info(
                "ADMIN_DELETE_FEEDBACK | admin_id=%s | feedback_id=%s | author_user_id=%s | "
                "category=%s | snippet=%r | status=DELETED | ip=%s",
                admin_id,
                fid,
                target_feedback["user_id"],
                target_feedback["category"],
                msg_snippet,
                request.remote_addr,
            )
            flash("Feedback deleted permanently.", "ok")
        else:
            audit_logger.warning(
                "ADMIN_DELETE_FEEDBACK_NOT_FOUND | admin_id=%s | attempted_feedback_id=%s | ip=%s",
                admin_id,
                fid,
                request.remote_addr,
            )
            flash("Feedback not found or already deleted.", "info")
            
    except Exception:
        error_logger.exception("ADMIN_DELETE_DB_ERROR | admin_id=%s | fid=%s", admin_id, fid)
        abort(500)
        
    return redirect(url_for("admin"))

# -----------------------------------------------------------------------------
# Generic Error Handling (Never Leak Database or Internal Details)
# -----------------------------------------------------------------------------

GENERIC_CLIENT_ERRORS = {
    400: ("Invalid Request", "Your request could not be validated. Please check your input and try again."),
    403: ("Access Denied", "You do not have permission to access this resource."),
    404: ("Page Not Found", "The requested page could not be found."),
    405: ("Method Not Allowed", "The requested action is not permitted."),
    413: ("Payload Too Large", "The submitted request exceeded the maximum allowed size."),
    429: ("Rate Limit Exceeded", "Too many requests. Please wait a few minutes before trying again."),
}

@app.errorhandler(Exception)
def handle_generic_exception(e):
    """
    Global error handler:
    - Never leaks database schema, SQL errors, or system details to the user.
    - Displays generic error message:
        Unable to process your request.
        Please try again later.
    - Stores detailed error information and tracebacks in logs/error.log.
    """
    code = getattr(e, "code", 500)
    
    # Check if it's an internal server error or unhandled database/Python exception
    if not isinstance(code, int) or code >= 500:
        # Full technical traceback stored exclusively in logs
        error_logger.exception(
            "INTERNAL_SERVER_ERROR | method=%s | path=%s | user_id=%s | ip=%s | error=%s",
            request.method,
            request.path,
            session.get("uid", "anonymous"),
            request.remote_addr,
            str(e),
        )
        return render_template(
            "error.html",
            title="Unable to process your request.",
            text="Please try again later.",
            code=500,
        ), 500

    # For known HTTP client errors (400, 403, 404, etc.)
    title, text = GENERIC_CLIENT_ERRORS.get(
        code, ("Unable to process your request.", "Please try again later.")
    )
    return render_template("error.html", title=title, text=text, code=code), code

# -----------------------------------------------------------------------------
# CLI Commands and Initialization
# -----------------------------------------------------------------------------

def process_cli_args():
    """Handle CLI utilities for admin setup and password resets."""
    if len(sys.argv) > 1:
        if sys.argv[1] == "--reset-admin" and len(sys.argv) > 2:
            new_pw = sys.argv[2]
            init_db(force_admin_password=new_pw)
            print(f"[SUCCESS] Admin password reset to: {new_pw}")
            sys.exit(0)
        elif sys.argv[1] == "--init-db":
            init_db()
            print("[SUCCESS] Database initialized.")
            sys.exit(0)

# Initialize database on startup
init_db()

if __name__ == "__main__":
    process_cli_args()
    print("\n* Campus Voice - Secure Online Feedback System")
    print(f"* Database: {DB_PATH}")
    print(f"* Logs: {LOGS_DIR}/(error.log, admin_audit.log)")
    print(f"* Session Inactivity Timeout: {IDLE_TIMEOUT_SECONDS // 60} minutes")
    print("* Running on http://127.0.0.1:5000\n")
    app.run(host="127.0.0.1", port=5000, debug=False)
