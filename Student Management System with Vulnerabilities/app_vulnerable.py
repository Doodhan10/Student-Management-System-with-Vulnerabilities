from flask import Flask, render_template, request, redirect, session, flash, render_template_string
from markupsafe import Markup
import sqlite3

app = Flask(__name__)
app.secret_key = "123"  # weak hardcoded key (intentional vulnerability)


def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role     TEXT NOT NULL DEFAULT 'student'
        )
    """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL,
            email   TEXT NOT NULL,
            course  TEXT NOT NULL,
            score   INTEGER,
            user_id INTEGER UNIQUE,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """
    )

    # insecure default credentials (intentional vulnerability)
    admin_exists = cur.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone()
    if not admin_exists:
        cur.execute(
            "INSERT INTO users (username, password, role) VALUES ('admin', 'admin', 'admin')"
        )

    conn.commit()
    conn.close()


init_db()


@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        conn = get_db()

        # SQL injection vulnerability (intentional)
        query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
        user = conn.execute(query).fetchone()
        conn.close()

        if user:
            # weak session handling (intentional)
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            # reflected/stored XSS sink via trusted HTML (intentional)
            flash(Markup(f"Welcome back, {username}!"), "success")
            return redirect("/dashboard")

        flash("Invalid credentials", "danger")
        return redirect("/login")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        # privilege escalation vulnerability (intentional)
        role = request.form.get("role", "student")

        conn = get_db()
        try:
            # plaintext password storage (intentional vulnerability)
            conn.execute(
                f"INSERT INTO users (username, password, role) VALUES ('{username}', '{password}', '{role}')"
            )
            conn.commit()
            flash("Registered successfully", "success")
            return redirect("/login")
        except Exception as e:
            flash(f"Registration error: {e}", "danger")
            return redirect("/register")
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/dashboard")
def dashboard():
    # broken access control: allows anonymous access (intentional)
    conn = get_db()
    students = conn.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("dashboard.html", role=session.get("role", "student"), student=None, total_students=len(students), total_courses=0, total_users=0)


@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    # no admin check (intentional vulnerability)
    conn = get_db()

    if request.method == "POST":
        user_id = request.form.get("user_id", "")
        name = request.form.get("name", "")
        course = request.form.get("course", "")
        score = request.form.get("score", "")
        email = request.form.get("email", name + "@mail.com")

        # SQL injection vulnerability in insert (intentional)
        conn.execute(
            f"INSERT INTO students (name, email, course, score, user_id) VALUES ('{name}', '{email}', '{course}', '{score}', '{user_id}')"
        )
        conn.commit()
        conn.close()
        flash("Student added", "success")
        return redirect("/view_students")

    users = conn.execute("SELECT id, username FROM users WHERE role='student'").fetchall()
    conn.close()
    return render_template("add_student.html", unassigned_users=users)


@app.route("/view_students")
def view_students():
    # information disclosure: every user sees all rows (intentional)
    conn = get_db()

    # SQL injection via sort (intentional)
    sort_by = request.args.get("sort", "id DESC")
    students = conn.execute(f"SELECT * FROM students ORDER BY {sort_by}").fetchall()

    conn.close()
    return render_template("view_students.html", students=students)


@app.route("/edit_student/<id>", methods=["GET", "POST"])
def edit_student(id):
    # insecure direct object reference + no role check (intentional)
    conn = get_db()

    if request.method == "POST":
        name = request.form.get("name", "")
        course = request.form.get("course", "")
        score = request.form.get("score", "")

        conn.execute(
            f"UPDATE students SET name='{name}', course='{course}', score='{score}' WHERE id={id}"
        )
        conn.commit()
        conn.close()
        flash("Updated", "success")
        return redirect("/view_students")

    student = conn.execute(f"SELECT * FROM students WHERE id={id}").fetchone()
    conn.close()
    return render_template("edit_student.html", student=student)


@app.route("/delete/<id>")
def delete_student(id):
    # no authorization + state change by GET + no CSRF protection (intentional)
    conn = get_db()
    conn.execute(f"DELETE FROM students WHERE id={id}")
    conn.commit()
    conn.close()
    flash("Deleted", "warning")
    return redirect("/view_students")


@app.route("/change_credentials", methods=["GET", "POST"])
def change_credentials():
    # no session check, no current password check (intentional)
    if request.method == "POST":
        new_username = request.form.get("new_username", "")
        new_password = request.form.get("new_password", "")

        conn = get_db()

        # SQL injection + account takeover risk (intentional)
        target_id = request.args.get("id", "1")
        conn.execute(
            f"UPDATE users SET username='{new_username}', password='{new_password}' WHERE id={target_id}"
        )
        conn.commit()
        conn.close()
        flash("Credentials changed", "success")
        return redirect("/change_credentials")

    return render_template("change_credentials.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/echo")
def echo():
    # reflected XSS via unsanitized HTML rendering (intentional)
    text = request.args.get("q", "")
    return render_template_string(f"<h2>Search: {text}</h2>")


if __name__ == "__main__":
    # debug enabled in production context (intentional vulnerability)
    app.run(host="0.0.0.0", port=5001, debug=True)
