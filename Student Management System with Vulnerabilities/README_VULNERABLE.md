# EduManage (Intentionally Vulnerable Version)
> This document explains the intentionally insecure implementation in `app_vulnerable.py` for academic security analysis.

## Purpose

This version is intentionally written with common web security mistakes so that:
- vulnerabilities can be identified and demonstrated,
- secure coding improvements can be applied in the main `app.py`,
- both insecure and secure implementations can be compared.

This file is for coursework only and must never be deployed.

---

## Run the Vulnerable App

```bash
python app_vulnerable.py
```

Default URL:
- `http://127.0.0.1:5001`

---

## Intentional Vulnerabilities Implemented

### 1. Weak hardcoded Flask secret key
- Location: `app_vulnerable.py` (`app.secret_key = "123"`)
- Risk: predictable key allows session tampering/forgery attempts.

### 2. Weak default admin account in plaintext
- Location: `init_db()` inserts `admin/admin`
- Risk: trivial brute-force/default credential compromise.

### 3. Plaintext password storage
- Location: `register()` inserts raw password directly into DB
- Risk: if DB is leaked, all user passwords are immediately exposed.

### 4. SQL Injection (multiple routes)
- Locations:
  - `login()` raw SQL built with f-string
  - `register()` raw SQL built with f-string
  - `add_student()` insert built with f-string
  - `view_students()` dynamic `ORDER BY` from query parameter
  - `edit_student()` update with untrusted route/form data
  - `delete_student()` delete with untrusted route data
  - `change_credentials()` update with untrusted query/form data
- Risk: authentication bypass, data theft, arbitrary data modification/deletion.

### 5. Broken Access Control
- Locations:
  - `dashboard()` allows access without login checks
  - `add_student()`, `edit_student()`, `delete_student()`, `change_credentials()` lack admin authorization checks
- Risk: unauthorized users can access/modify privileged functionality.

### 6. Insecure Direct Object Reference (IDOR)
- Location: `edit_student/<id>` and `delete/<id>` with no ownership or role validation
- Risk: attacker can alter URL IDs to edit/delete other records.

### 7. Information Disclosure
- Location: `view_students()` always returns all student records
- Risk: student users can view data that should be restricted.

### 8. Privilege Escalation by user input
- Location: `register()` accepts role from form (`request.form.get("role", "student")`)
- Risk: attacker can self-register as `admin`.

### 9. Cross-Site Scripting (XSS)
- Locations:
  - `flash(Markup(f"Welcome back, {username}!"))`
  - `/echo` endpoint using `render_template_string(f"...{text}...")`
- Risk: attacker-controlled scripts can execute in victim browser.

### 10. CSRF-prone destructive action via GET
- Location: `delete/<id>` performs deletion on GET request
- Risk: malicious link/image can trigger unwanted deletion.

### 11. Insecure credential change flow
- Location: `change_credentials()`
- Intentional flaws:
  - no login check,
  - no current-password verification,
  - account target chosen from query string (`?id=...`),
  - SQL injection in update query.
- Risk: account takeover and unauthorized credential resets.

### 12. Debug mode enabled and external bind
- Location: `app.run(host="0.0.0.0", debug=True)`
- Risk: debugger exposure and internal information leakage.

---

## Security Controls Intentionally Missing

The vulnerable version intentionally omits:
- parameterized SQL queries,
- password hashing,
- role-based route guards,
- CSRF protection,
- secure session settings,
- strict input validation,
- secure error handling,
- least-privilege data access.

---

## Comparison Strategy for Report

Use the following mapping in your submission:
1. Show vulnerable logic in `app_vulnerable.py`.
2. Show secure equivalent in `app.py`.
3. Explain risk and remediation for each issue.
4. Demonstrate at least one exploit path and one fixed path.

---

## Important Note

`app_vulnerable.py` is intentionally insecure for educational demonstration only.
Do not use this code in production or public environments.
