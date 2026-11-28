"""
Security module for Campus Voice Online Feedback System.
Provides input validation, suspicious input detection, password policies,
and brute-force throttling.
"""

import html
import re
import secrets
import time
from typing import Tuple, Optional, List

# -----------------------------------------------------------------------------
# Validation Patterns
# -----------------------------------------------------------------------------

# Name: 2 to 60 characters, starts with a letter, allows letters, spaces, hyphens, periods, apostrophes
NAME_REGEX = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,59}$")

# Email: RFC-compliant practical pattern, max 120 chars total, standard domain with 2+ char TLD
EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$"
)

# Suspicious Input: Detects XSS, SQL injection keywords, dangerous protocols, and control characters
SUSPICIOUS_REGEX = re.compile(
    r"("
    # XSS & Dangerous HTML Tags
    r"<\s*/?\s*(script|iframe|object|embed|applet|style|link|meta|svg|img|body|html|form|input)\b|"
    # Event Handlers (e.g. onload=, onerror=, onclick=)
    r"\bon[a-zA-Z]+\s*=|"
    # Dangerous URI schemes
    r"javascript\s*:|vbscript\s*:|data\s*:\s*text/html|"
    # SQL Injection tokens and boolean payloads
    r"\b(union\s+select|drop\s+table|insert\s+into|delete\s+from|update\s+\w+\s+set)\b|"
    r"(--|#|/\*|\*/)|"
    r"'\s*(or|and)\s*'?\d|"
    r"'\s*(or|and)\s*['\"][^'\"]*['\"]\s*=\s*['\"][^'\"]*|"
    r";\s*(drop|select|insert|update|delete|create|alter)\b|"
    # Null bytes and directory traversal
    r"\x00|\.\./|\.\.\\"
    r")",
    re.IGNORECASE,
)

MIN_FEEDBACK_LENGTH = 10
MAX_FEEDBACK_LENGTH = 500
ALLOWED_CATEGORIES = ["Academics", "Faculty", "Facilities", "Hostel", "Library", "Other"]

# In-memory throttle store for brute force protection: { "ip|email": [timestamps] }
FAILED_ATTEMPTS: dict[str, List[float]] = {}
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_WINDOW_SECONDS = 300  # 5 minutes


# -----------------------------------------------------------------------------
# Input Sanitization and Normalization
# -----------------------------------------------------------------------------

def clean_input(value: Optional[str]) -> str:
    """Strip leading/trailing whitespace and normalize internal whitespace sequences."""
    if not value:
        return ""
    # Collapse multiple consecutive whitespace characters to a single space
    return re.sub(r"\s+", " ", value.strip())


def normalize_newlines(value: Optional[str]) -> str:
    """Normalize Windows and Mac carriage returns to standard UNIX newlines."""
    if not value:
        return ""
    return re.sub(r"\r\n?", "\n", value.strip())


# -----------------------------------------------------------------------------
# Validation Functions
# -----------------------------------------------------------------------------

def validate_name(name: str) -> Tuple[bool, Optional[str]]:
    """Validate full name according to policy."""
    cleaned = clean_input(name)
    if not cleaned:
        return False, "Full name is required."
    if len(cleaned) < 2 or len(cleaned) > 60:
        return False, "Name must be between 2 and 60 characters."
    if not NAME_REGEX.match(cleaned):
        return False, "Name contains invalid characters. Use letters, spaces, hyphens, periods, or apostrophes only."
    if is_suspicious_input(cleaned):
        return False, "Name contains forbidden patterns or script characters."
    return True, None


def validate_email(email: str) -> Tuple[bool, Optional[str]]:
    """Validate email address format and length."""
    cleaned = clean_input(email).lower()
    if not cleaned:
        return False, "Email address is required."
    if len(cleaned) > 120:
        return False, "Email address must not exceed 120 characters."
    if not EMAIL_REGEX.match(cleaned):
        return False, "Please enter a valid email address (e.g., student@college.edu)."
    if is_suspicious_input(cleaned):
        return False, "Email address contains forbidden characters."
    return True, None


def validate_password(password: str) -> Tuple[bool, Optional[str]]:
    """Validate password strength."""
    if not password:
        return False, "Password is required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password must not exceed 128 characters."
    if not re.search(r"[A-Za-z]", password):
        return False, "Password must contain at least one letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."
    return True, None


def validate_feedback(category: str, message: str) -> Tuple[bool, Optional[str]]:
    """Validate category selection and feedback message length."""
    if category not in ALLOWED_CATEGORIES:
        return False, "Please select a valid feedback category from the list."
    
    normalized_msg = normalize_newlines(message)
    msg_len = len(normalized_msg)
    
    if msg_len < MIN_FEEDBACK_LENGTH or msg_len > MAX_FEEDBACK_LENGTH:
        return False, f"Feedback must be between {MIN_FEEDBACK_LENGTH} and {MAX_FEEDBACK_LENGTH} characters."
    
    if is_suspicious_input(normalized_msg):
        return False, "Your submission contains forbidden characters or script patterns. Please use plain text only."
    
    return True, None


def is_suspicious_input(*values: Optional[str]) -> bool:
    """Scan arbitrary input strings for malicious attack patterns (XSS, SQLi, null bytes)."""
    for val in values:
        if not val:
            continue
        if SUSPICIOUS_REGEX.search(val):
            return True
    return False


# -----------------------------------------------------------------------------
# Brute-Force Rate Limiting
# -----------------------------------------------------------------------------

def is_rate_limited(key: str) -> bool:
    """Check whether an IP/email pair has exceeded the failure limit."""
    now = time.time()
    # Prune old timestamps
    attempts = [t for t in FAILED_ATTEMPTS.get(key, []) if now - t < LOCKOUT_WINDOW_SECONDS]
    FAILED_ATTEMPTS[key] = attempts
    return len(attempts) >= MAX_LOGIN_ATTEMPTS


def record_failed_attempt(key: str) -> None:
    """Record a failed login timestamp for the given identifier."""
    now = time.time()
    attempts = [t for t in FAILED_ATTEMPTS.get(key, []) if now - t < LOCKOUT_WINDOW_SECONDS]
    attempts.append(now)
    FAILED_ATTEMPTS[key] = attempts


def clear_failed_attempts(key: str) -> None:
    """Clear failed attempts on successful login."""
    FAILED_ATTEMPTS.pop(key, None)


# -----------------------------------------------------------------------------
# CSRF Helpers
# -----------------------------------------------------------------------------

def generate_csrf_token() -> str:
    """Generate a cryptographically secure hex token for CSRF protection."""
    return secrets.token_hex(32)


def constant_time_compare(val1: Optional[str], val2: Optional[str]) -> bool:
    """Compare two strings in constant time to prevent timing attacks."""
    if not val1 or not val2:
        return False
    return secrets.compare_digest(val1, val2)
