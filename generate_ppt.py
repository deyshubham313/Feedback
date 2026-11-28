import sys
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

def create_presentation(output_path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]  # completely blank slide

    # Theme Colors
    BG_DARK = RGBColor(15, 23, 42)        # Slate 900
    BG_LIGHT = RGBColor(248, 250, 252)    # Slate 50
    CARD_BG = RGBColor(255, 255, 255)     # White
    CARD_BORDER = RGBColor(226, 232, 240) # Slate 200
    PRIMARY = RGBColor(37, 99, 235)       # Blue 600
    PRIMARY_LIGHT = RGBColor(239, 246, 255) # Blue 50
    TEXT_DARK = RGBColor(15, 23, 42)      # Slate 900
    TEXT_MUTED = RGBColor(100, 116, 139)  # Slate 500
    TEXT_WHITE = RGBColor(255, 255, 255)
    ACCENT_TEAL = RGBColor(13, 148, 136)  # Teal 600
    ACCENT_GREEN = RGBColor(22, 163, 74)  # Green 600
    ACCENT_RED = RGBColor(220, 38, 38)    # Red 600

    def add_header(slide, title, category="CAMPUS VOICE - SECURE ONLINE FEEDBACK SYSTEM"):
        # Top banner background
        top_bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.15))
        top_bg.fill.solid()
        top_bg.fill.fore_color.rgb = BG_DARK
        top_bg.line.fill.background()

        # Category text
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.12), Inches(11.7), Inches(0.3))
        cat_tf = cat_box.text_frame
        cat_tf.word_wrap = True
        cat_p = cat_tf.paragraphs[0]
        cat_p.text = category.upper()
        cat_p.font.size = Pt(10)
        cat_p.font.bold = True
        cat_p.font.color.rgb = RGBColor(147, 197, 253) # Light blue

        # Title text
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.38), Inches(11.7), Inches(0.6))
        title_tf = title_box.text_frame
        title_tf.word_wrap = True
        title_p = title_tf.paragraphs[0]
        title_p.text = title
        title_p.font.size = Pt(22)
        title_p.font.bold = True
        title_p.font.color.rgb = TEXT_WHITE

    def set_slide_bg(slide, color):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = color
        bg.line.fill.background()
        return bg

    def add_card(slide, left, top, width, height, title, items, border_color=CARD_BORDER, bg_color=CARD_BG, title_color=PRIMARY):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        card.line.color.rgb = border_color
        card.line.width = Pt(1.5)

        tb = slide.shapes.add_textbox(left + Inches(0.25), top + Inches(0.2), width - Inches(0.5), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = title_color
        p.space_after = Pt(12)

        for item in items:
            p = tf.add_paragraph()
            p.text = f"• {item}"
            p.font.size = Pt(13)
            p.font.color.rgb = TEXT_DARK
            p.space_after = Pt(8)

    # -------------------------------------------------------------
    # SLIDE 1: TITLE SLIDE (Dark Theme)
    # -------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, BG_DARK)

    # Title & Subtitle in single frame for perfect spacing
    s1_tb = s1.shapes.add_textbox(Inches(1.0), Inches(0.9), Inches(11.333), Inches(3.2))
    s1_tf = s1_tb.text_frame
    s1_tf.word_wrap = True

    p = s1_tf.paragraphs[0]
    p.text = "Campus Voice"
    p.font.size = Pt(42)
    p.font.bold = True
    p.font.color.rgb = RGBColor(96, 165, 250) # Blue 400
    p.space_after = Pt(2)

    p2 = s1_tf.add_paragraph()
    p2.text = "Secure Online Feedback System"
    p2.font.size = Pt(32)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_WHITE
    p2.space_after = Pt(12)

    p3 = s1_tf.add_paragraph()
    p3.text = "A hardened web application designed for universities with role-based access control, parameterized queries, strict input sanitization, and comprehensive audit logging."
    p3.font.size = Pt(14)
    p3.font.color.rgb = RGBColor(203, 213, 225)
    p3.space_after = Pt(10)

    # Student Profile Card on Slide 1
    prof_card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(3.9), Inches(11.333), Inches(1.8))
    prof_card.fill.solid()
    prof_card.fill.fore_color.rgb = RGBColor(30, 41, 59) # Slate 800
    prof_card.line.color.rgb = RGBColor(59, 130, 246)   # Blue 500
    prof_card.line.width = Pt(1.5)

    prof_tb = s1.shapes.add_textbox(Inches(1.3), Inches(4.05), Inches(10.7), Inches(1.5))
    prof_tf = prof_tb.text_frame
    prof_tf.word_wrap = True
    prof_p = prof_tf.paragraphs[0]
    prof_p.text = "STUDENT & PROJECT DETAILS"
    prof_p.font.size = Pt(11)
    prof_p.font.bold = True
    prof_p.font.color.rgb = RGBColor(147, 197, 253)
    prof_p.space_after = Pt(8)

    # 3 columns inside profile card: Name, Roll No, Branch
    details_items = [
        ("Student Name", "Shubham Dey"),
        ("Roll Number", "2301420012"),
        ("Program / Branch", "B.Tech CSE (Data Science)")
    ]
    det_x = Inches(1.3)
    for label, val in details_items:
        det_box = s1.shapes.add_textbox(det_x, Inches(4.45), Inches(3.4), Inches(1.0))
        d_tf = det_box.text_frame
        d_tf.word_wrap = True
        p_lbl = d_tf.paragraphs[0]
        p_lbl.text = label.upper()
        p_lbl.font.size = Pt(9)
        p_lbl.font.color.rgb = RGBColor(148, 163, 184)
        p_lbl.space_after = Pt(2)
        
        p_val = d_tf.add_paragraph()
        p_val.text = val
        p_val.font.size = Pt(16)
        p_val.font.bold = True
        p_val.font.color.rgb = TEXT_WHITE
        det_x += Inches(3.6)

    # Badges row
    badges = [
        "Flask 3.0+", "SQLite3 Parameterized", "Zero-Trust RBAC", "16 Automated Tests Passed"
    ]
    badge_left = Inches(1.0)
    for b in badges:
        bw = Inches(2.6)
        b_shape = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, badge_left, Inches(5.95), bw, Inches(0.45))
        b_shape.fill.solid()
        b_shape.fill.fore_color.rgb = RGBColor(15, 23, 42)
        b_shape.line.color.rgb = RGBColor(51, 65, 85)
        b_tf = b_shape.text_frame
        b_p = b_tf.paragraphs[0]
        b_p.text = b
        b_p.font.size = Pt(10)
        b_p.font.bold = True
        b_p.font.color.rgb = RGBColor(191, 219, 254)
        b_p.alignment = PP_ALIGN.CENTER
        badge_left += bw + Inches(0.25)

    # Footer author
    f_tb = s1.shapes.add_textbox(Inches(1.0), Inches(6.6), Inches(11.333), Inches(0.4))
    f_p = f_tb.text_frame.paragraphs[0]
    f_p.text = "GitHub Repository: https://github.com/deyshubham313/Feedback"
    f_p.font.size = Pt(11)
    f_p.font.color.rgb = RGBColor(148, 163, 184)

    # -------------------------------------------------------------
    # SLIDE 2: PROBLEM STATEMENT & PROJECT OBJECTIVES
    # -------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2, BG_LIGHT)
    add_header(s2, "Problem Statement & Core Objectives")

    add_card(s2, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.4),
             "The Problem in Campus Feedback",
             [
                 "Traditional feedback boxes lack confidentiality and student accountability.",
                 "Common campus web apps are prone to SQL Injection, Cross-Site Scripting (XSS), and session hijacking.",
                 "Lack of administrative audit trails allows unmonitored deletions and privacy leaks.",
                 "Unhandled exceptions expose server architectures, SQL errors, and table structures to end-users.",
                 "Students cannot verify the status or history of their own submissions."
             ],
             border_color=RGBColor(254, 202, 202), bg_color=CARD_BG, title_color=ACCENT_RED)

    add_card(s2, Inches(6.9), Inches(1.5), Inches(5.6), Inches(5.4),
             "Project Objectives & Solution",
             [
                 "Deploy a hardened, lightweight portal with role-segregated student and admin workspaces.",
                 "Enforce multi-layer defense: server-side input validation, suspicious input scanner, and CSRF protection.",
                 "Implement strict Role-Based Access Control (RBAC) with HTTP 403 enforcement.",
                 "Guarantee zero schema disclosure through generic error pages and rotating backend error logs.",
                 "Provide a tamper-evident audit log for every administrative review and moderation action."
             ],
             border_color=RGBColor(187, 247, 208), bg_color=CARD_BG, title_color=ACCENT_GREEN)

    # -------------------------------------------------------------
    # SLIDE 3: SYSTEM ARCHITECTURE & DATA FLOW
    # -------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3, BG_LIGHT)
    add_header(s3, "System Architecture & 3-Tier Design")

    layers = [
        ("1. Presentation Tier (Frontend)",
         ["Clean responsive interface (HTML5 / Modern CSS)",
          "Client-side character countdown (10 to 500 chars)",
          "Modal dialogs with CSRF tokens for destructive actions",
          "Real-time validation feedback to prevent invalid submissions"],
         RGBColor(37, 99, 235)),
        ("2. Application Tier (Flask Server)",
         ["Security middleware & session activity monitor",
          "Custom Regex validation for names, emails, & content",
          "Suspicious pattern rejection (SQLi, XSS, Path Traversal)",
          "Role-based route guards (@login_required decorator)"],
         RGBColor(13, 148, 136)),
        ("3. Storage & Audit Tier",
         ["SQLite3 with foreign key cascades enabled",
          "100% Parameterized queries with prepared statements",
          "Dedicated logs/admin_audit.log for moderation tracking",
          "Safeguarded logs/error.log for internal tracebacks"],
         RGBColor(99, 102, 241))
    ]

    col_left = Inches(0.8)
    for title, points, color in layers:
        add_card(s3, col_left, Inches(1.5), Inches(3.64), Inches(5.4), title, points, title_color=color)
        col_left += Inches(3.95)

    # -------------------------------------------------------------
    # SLIDE 4: USER & ADMIN ROLES (RBAC)
    # -------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4, BG_LIGHT)
    add_header(s4, "Role-Based Access Control (RBAC) & Features")

    add_card(s4, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.4),
             "Student / Registered User Features",
             [
                 "Self-Registration: Full name, university email, and password.",
                 "Password Security: Hashed with salted scrypt/PBKDF2.",
                 "Feedback Submission: Category selection (Academics, Faculty, Facilities, Hostel, Library, Other).",
                 "Length Constraint: 10 to 500 characters strictly validated.",
                 "Data Privacy: Strictly scoped queries (SELECT WHERE user_id = session['uid']); students can never view peers' feedback."
             ],
             border_color=RGBColor(191, 219, 254), bg_color=CARD_BG, title_color=PRIMARY)

    add_card(s4, Inches(6.9), Inches(1.5), Inches(5.6), Inches(5.4),
             "Campus Administrator Features",
             [
                 "Central Admin Login: Dedicated credential check & rate limiting.",
                 "Campus Overview: Real-time table of all student submissions.",
                 "Dynamic Filtering: Filter feedback by category instantly.",
                 "Content Moderation: Secure deletion of abusive or resolved feedback.",
                 "Audit Logging: All logins, filters, views, and deletions logged.",
                 "RBAC Barrier: Unauthorized non-admin attempts yield 403 Forbidden and log security alerts."
             ],
             border_color=RGBColor(254, 215, 170), bg_color=CARD_BG, title_color=RGBColor(194, 65, 12))

    # -------------------------------------------------------------
    # SLIDE 5: SECURITY REQUIREMENTS IMPLEMENTATION MATRIX
    # -------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5, BG_LIGHT)
    add_header(s5, "Security Engineering Matrix & Safeguards")

    sec_cards = [
        ("Input Validation", "Server regex checks for 2-60 char names, RFC email standards, and 10-500 char messages.", PRIMARY),
        ("Attack Rejection", "Pattern scanner catches XSS (<script>, onload), SQLi (UNION, DROP, ' OR '1'='1), & null bytes.", ACCENT_RED),
        ("Parameterized SQL", "100% prepared statements with '?' placeholders across all DB queries. Zero string concatenation.", ACCENT_GREEN),
        ("Password Hashing", "Passwords hashed using salted werkzeug.security hashes. Never stored in plaintext or logs.", ACCENT_TEAL),
        ("Session Protection", "15-minute idle timeout with automatic eviction, HttpOnly, SameSite=Lax, and Secure cookie flags.", RGBColor(168, 85, 247)),
        ("Zero Schema Leakage", "Generic user error message ('Unable to process your request.'); detailed tracebacks routed to error.log.", RGBColor(234, 88, 12))
    ]

    coords = [
        (Inches(0.8), Inches(1.5)),
        (Inches(4.8), Inches(1.5)),
        (Inches(8.8), Inches(1.5)),
        (Inches(0.8), Inches(4.3)),
        (Inches(4.8), Inches(4.3)),
        (Inches(8.8), Inches(4.3))
    ]

    for (title, desc, color), (x, y) in zip(sec_cards, coords):
        card = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(3.7), Inches(2.6))
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = CARD_BORDER
        card.line.width = Pt(1.5)

        tb = s5.shapes.add_textbox(x + Inches(0.2), y + Inches(0.2), Inches(3.3), Inches(2.2))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = color
        p.space_after = Pt(10)

        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(13)
        p2.font.color.rgb = TEXT_DARK

    # -------------------------------------------------------------
    # SLIDE 6: AUDIT TRAIL & ERROR HANDLING
    # -------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s6, BG_LIGHT)
    add_header(s6, "Administrative Audit Trail & Safe Error Handling")

    add_card(s6, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.4),
             "Dedicated Audit Trail (logs/admin_audit.log)",
             [
                 "Timestamped event records for every administrative activity.",
                 "ADMIN_LOGIN & ADMIN_LOGOUT tracking with IP and session ID.",
                 "ADMIN_VIEW_FEEDBACK events logged when moderation dashboard opens.",
                 "ADMIN_DELETE_FEEDBACK records exact item ID, category, snippet, and student ID.",
                 "RBAC_VIOLATION logged when unauthorized users probe admin endpoints.",
                 "Rotating file handler prevents disk exhaustion (max 2MB, 5 backups)."
             ],
             border_color=RGBColor(191, 219, 254), bg_color=CARD_BG, title_color=PRIMARY)

    add_card(s6, Inches(6.9), Inches(1.5), Inches(5.6), Inches(5.4),
             "Generic Production Errors vs Internal Logs",
             [
                 "User View: Strict production error page (HTTP 500 / 404).",
                 "User Message: 'Unable to process your request. Please try again later.'",
                 "Never Leaks: Hostnames, port numbers (e.g. localhost:3306), database table names, or code paths.",
                 "Developer View: Full stack traces and security alerts safely written to logs/error.log.",
                 "Prevents reconnaissance attackers from profiling the server stack."
             ],
             border_color=RGBColor(254, 215, 170), bg_color=CARD_BG, title_color=RGBColor(194, 65, 12))

    # -------------------------------------------------------------
    # SLIDE 7: DATABASE SCHEMA & DATA MODEL
    # -------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7, BG_LIGHT)
    add_header(s7, "Database Architecture (SQLite3)")

    add_card(s7, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.4),
             "Table: users",
             [
                 "id: INTEGER PRIMARY KEY AUTOINCREMENT",
                 "name: TEXT NOT NULL (Cleaned, 2-60 chars)",
                 "email: TEXT NOT NULL UNIQUE (Normalized lowercase)",
                 "password_hash: TEXT NOT NULL (Salted hash)",
                 "role: TEXT NOT NULL CHECK(role IN ('user', 'admin'))",
                 "created_at: TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP",
                 "Auto-seeded default admin account with reset CLI option."
             ],
             border_color=RGBColor(226, 232, 240), bg_color=CARD_BG, title_color=PRIMARY)

    add_card(s7, Inches(6.9), Inches(1.5), Inches(5.6), Inches(5.4),
             "Table: feedback",
             [
                 "id: INTEGER PRIMARY KEY AUTOINCREMENT",
                 "user_id: INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE",
                 "category: TEXT NOT NULL CHECK(category IN allowed_list)",
                 "message: TEXT NOT NULL (10 to 500 characters)",
                 "created_at: TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP",
                 "PRAGMA foreign_keys = ON enforced on every DB connection.",
                 "Cascading deletes ensure no orphaned feedback remains."
             ],
             border_color=RGBColor(226, 232, 240), bg_color=CARD_BG, title_color=ACCENT_TEAL)

    # -------------------------------------------------------------
    # SLIDE 8: AUTOMATED TESTING SUITE
    # -------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s8, BG_LIGHT)
    add_header(s8, "Automated Test Suite (16 Security & Functional Tests)")

    tests = [
        ("1. Input Validators", "test_validate_name, test_validate_email, test_validate_password, test_validate_feedback_length"),
        ("2. Exploit Filters", "test_suspicious_input_detection, test_registration_rejects_suspicious_input, test_feedback_submission_rejects_suspicious_script"),
        ("3. Auth & RBAC", "test_user_registration_success, test_rbac_unauthenticated_access_redirects_to_login, test_rbac_user_denied_admin_access_with_403"),
        ("4. Data Isolation", "test_user_submit_and_view_own_feedback (confirms students cannot view feedback of others)"),
        ("5. Audit & Admin", "test_admin_login_and_view_all_feedback_with_audit_log, test_admin_delete_inappropriate_feedback"),
        ("6. Session & Errors", "test_session_inactivity_timeout (15 min cutoff), test_generic_error_message_on_database_error (zero schema leaks)")
    ]

    card_y = Inches(1.4)
    for title, desc in tests:
        t_card = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), card_y, Inches(11.733), Inches(0.8))
        t_card.fill.solid()
        t_card.fill.fore_color.rgb = CARD_BG
        t_card.line.color.rgb = CARD_BORDER

        tb = s8.shapes.add_textbox(Inches(1.0), card_y + Inches(0.12), Inches(11.3), Inches(0.55))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p = tf.paragraphs[0]
        p.text = f"{title}: "
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = PRIMARY

        run = p.add_run()
        run.text = desc
        run.font.size = Pt(12)
        run.font.bold = False
        run.font.color.rgb = TEXT_DARK

        card_y += Inches(0.9)

    # -------------------------------------------------------------
    # SLIDE 9: TECHNOLOGY STACK & DEPLOYMENT
    # -------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s9, BG_LIGHT)
    add_header(s9, "Technology Stack & Quick Start")

    add_card(s9, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.4),
             "Technology Stack",
             [
                 "Backend Framework: Python 3.10+ & Flask 3.0+",
                 "Security Utilities: Werkzeug (scrypt/PBKDF2), Secrets library",
                 "Database: SQLite3 with Foreign Key constraints",
                 "Frontend: Semantic HTML5, Custom Responsive CSS3, Vanilla JS",
                 "Testing Framework: Pytest 8.0+",
                 "Logging: Python standard logging with RotatingFileHandler"
             ],
             border_color=RGBColor(226, 232, 240), bg_color=CARD_BG, title_color=PRIMARY)

    add_card(s9, Inches(6.9), Inches(1.5), Inches(5.6), Inches(5.4),
             "Setup & Execution Commands",
             [
                 "1. Clone repository:\n   git clone https://github.com/deyshubham313/Feedback.git",
                 "2. Install dependencies:\n   pip install -r requirements.txt",
                 "3. Run automated test suite:\n   python -m pytest -v",
                 "4. Launch application:\n   python app.py",
                 "5. Access local server at:\n   http://127.0.0.1:5000",
                 "6. Default Admin: admin@college.edu / Admin@College2026!"
             ],
             border_color=RGBColor(187, 247, 208), bg_color=CARD_BG, title_color=ACCENT_GREEN)

    # -------------------------------------------------------------
    # SLIDE 10: CONCLUSION & FUTURE ROADMAP
    # -------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s10, BG_DARK)

    # Header
    top_bg = s10.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.15))
    top_bg.fill.solid()
    top_bg.fill.fore_color.rgb = RGBColor(30, 41, 59)
    top_bg.line.fill.background()

    tb = s10.shapes.add_textbox(Inches(0.8), Inches(0.3), Inches(11.7), Inches(0.6))
    p = tb.text_frame.paragraphs[0]
    p.text = "Summary & Future Roadmap"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE

    # Left card: Key Takeaways
    c1 = s10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.6), Inches(5.6), Inches(4.5))
    c1.fill.solid()
    c1.fill.fore_color.rgb = RGBColor(30, 41, 59)
    c1.line.color.rgb = RGBColor(51, 65, 85)
    tb1 = s10.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(5.0), Inches(4.0))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "Key Takeaways"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = RGBColor(96, 165, 250)
    p.space_after = Pt(12)
    takeaways = [
        "Eliminates OWASP Top 10 risks: SQLi, Stored XSS, and Broken Access Control.",
        "Zero schema or server architecture leakage to end users.",
        "Complete institutional transparency through automated administrative audit logs.",
        "Production-ready structure with 16 comprehensive automated test suites."
    ]
    for t in takeaways:
        p = tf1.add_paragraph()
        p.text = f"✔  {t}"
        p.font.size = Pt(13)
        p.font.color.rgb = RGBColor(226, 232, 240)
        p.space_after = Pt(10)

    # Right card: Future Roadmap
    c2 = s10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.9), Inches(1.6), Inches(5.6), Inches(4.5))
    c2.fill.solid()
    c2.fill.fore_color.rgb = RGBColor(30, 41, 59)
    c2.line.color.rgb = RGBColor(51, 65, 85)
    tb2 = s10.shapes.add_textbox(Inches(7.2), Inches(1.8), Inches(5.0), Inches(4.0))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    p = tf2.paragraphs[0]
    p.text = "Future Roadmap"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = RGBColor(52, 211, 153)
    p.space_after = Pt(12)
    roadmap = [
        "AI-Powered Sentiment Analysis for automatic severity classification.",
        "Anonymous Submission Mode with cryptographic token validation.",
        "Email notifications to department heads upon category submission.",
        "Exportable compliance & analytical reports (CSV / PDF)."
    ]
    for r in roadmap:
        p = tf2.add_paragraph()
        p.text = f"➜  {r}"
        p.font.size = Pt(13)
        p.font.color.rgb = RGBColor(226, 232, 240)
        p.space_after = Pt(10)

    # Thank you footer
    f_box = s10.shapes.add_textbox(Inches(0.8), Inches(6.25), Inches(11.733), Inches(0.8))
    f_p = f_box.text_frame.paragraphs[0]
    f_p.text = "Thank You! Questions & Discussion Welcome."
    f_p.font.size = Pt(16)
    f_p.font.bold = True
    f_p.font.color.rgb = TEXT_WHITE
    f_p.alignment = PP_ALIGN.CENTER
    f_p.space_after = Pt(4)

    f_p2 = f_box.text_frame.add_paragraph()
    f_p2.text = "Presented by: Shubham Dey (Roll No: 2301420012) | B.Tech CSE (Data Science) | GitHub: deyshubham313/Feedback"
    f_p2.font.size = Pt(12)
    f_p2.font.color.rgb = RGBColor(148, 163, 184)
    f_p2.alignment = PP_ALIGN.CENTER

    try:
        prs.save(output_path)
        print(f"Presentation saved successfully to {output_path}")
    except PermissionError:
        alt_path = os.path.join(os.path.dirname(output_path), "Campus_Voice_Feedback_System_Updated.pptx")
        prs.save(alt_path)
        print(f"Primary file is currently open in PowerPoint. Saved updated presentation to {alt_path}")

if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Campus_Voice_Feedback_System.pptx")
    create_presentation(out)
