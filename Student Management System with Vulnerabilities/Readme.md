# EduManage
> A role-based Student Management System built with Flask + SQLite. Supports Admin and Student roles with secure login, CRUD operations, and session management.

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/[your-username]/edumanage.git
cd edumanage

# 2. (Optional but recommended) Create a virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install flask werkzeug

# 4. Run the app
python app.py
# → App starts at http://127.0.0.1:5000
```

### Run Intentionally Vulnerable Version (For Demonstration)

```bash
python app_vulnerable.py
# → Vulnerable demo app starts at http://127.0.0.1:5001
```
This file is deliberately insecure for coursework comparison only. Do not deploy it.
Detailed vulnerability documentation: `README_VULNERABLE.md`

---

## Default Login

```
Username : admin1
Password : admin1234
```
> Change these immediately after first login via **Navbar → My Credentials**

---

## Project Structure

```
edumanage/
│
├── app.py                        # Main Flask app — all routes & DB logic
├── database.db                   # Auto-created on first run (do NOT delete between restarts)
│
├── templates/
│   ├── login.html                # Login page
│   ├── register.html             # Student self-registration
│   ├── dashboard.html            # Role-aware home (Admin stats / Student profile)
│   ├── add_student.html          # Admin — enrol a student
│   ├── view_students.html        # Admin — all records | Student — own record
│   ├── edit_student.html         # Admin — edit student details
│   └── change_credentials.html  # Admin — update username/password
│
├── static/
│   ├── style.css                 # App stylesheet
│   └── js/script.js             # Delete modal, live search, alert auto-dismiss
│
└── README.md
```

---

## User Roles

| Action | Admin | Student |
|---|:---:|:---:|
| Register / Login / Logout | ✅ | ✅ |
| View own profile | ✅ | ✅ |
| View all students | ✅ | ❌ |
| Enrol a student | ✅ | ❌ |
| Edit student record | ✅ | ❌ |
| Delete student record | ✅ | ❌ |
| Change own credentials | ✅ | ❌ |

---

## How to Use

### As Admin
```
1. Log in with admin credentials
2. Dashboard      → see total students, courses, registered users
3. Add Student    → pick a registered user from dropdown, fill academic details
4. Students       → search, edit, or delete any record
5. My Credentials → change username/password (current password required)
6. Logout         → session fully cleared
```

### As Student
```
1. Go to /register → create your account
2. Tell your admin your username so they can enrol you
3. Log in          → Dashboard shows your name, course, and score
4. My Record       → view your academic details
5. Admin pages     → you'll be redirected automatically (access denied)
```

---

## Security Features

```python
# Passwords hashed with PBKDF2-HMAC-SHA256 (never stored as plaintext)
generate_password_hash(password)

# All DB queries use parameterised statements (SQL injection proof)
conn.execute("SELECT * FROM users WHERE username = ?", (username,))

# Every admin route checks session role before doing anything
if session.get('role') != 'admin':
    return redirect('/dashboard')       # access denied — no logic runs

# Jinja2 auto-escapes all template output by default (XSS safe)
# The |safe filter is NOT used anywhere in templates

# Credential changes require current password re-verification
# Secret key signs all session cookies — role cannot be tampered client-side
```

---

## Known Limitations (Future Work)

- Secret key is hardcoded  → move to os.environ.get('SECRET_KEY') before production
- No CSRF tokens           → add Flask-WTF for POST form protection
- No login rate limiting   → add Flask-Limiter to prevent brute-force attacks
- No HTTPS                 → configure via Nginx + Let's Encrypt at deployment
- No audit logging         → add Python logging for auth events and access denials


---

## Run Security Scan (SAST)

```bash
# Install Bandit — Python static analysis tool
pip install bandit

# Scan the app
bandit -r app.py -f txt

# Expected results:
# HIGH   → 0 issues
# MEDIUM → 2 issues (hardcoded secret key + parameterised query false positive)
# LOW    → 0 issues
```

---

## Dependencies

```
flask      — Web framework and routing
werkzeug   — Password hashing (PBKDF2-HMAC-SHA256)
sqlite3    — Built-in Python DB (no install needed)
jinja2     — Templating with auto HTML-escaping (bundled with Flask)
```

---

## Notes


- database.db is auto-created on first run — no manual setup needed
- Do NOT delete database.db between restarts (all data is preserved)
- Only delete database.db if you want a completely fresh start
- Default admin account is seeded only if no admin exists in the DB
- Students must register first, then admin enrols them manually

---

*National College of Ireland · Secure Web Development CA · 2026*
