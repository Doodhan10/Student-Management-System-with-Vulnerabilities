from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'secret123'  # TODO: move to env variable in production

# ─────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────

def get_db():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role     TEXT NOT NULL DEFAULT 'student'
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL,
            email   TEXT NOT NULL,
            course  TEXT NOT NULL,
            score   INTEGER,
            user_id INTEGER UNIQUE,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    # Seed default admin if no admin exists yet
    existing_admin = cur.execute(
        "SELECT id FROM users WHERE role = 'admin' LIMIT 1"
    ).fetchone()

    if not existing_admin:
        from werkzeug.security import generate_password_hash
        cur.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ('admin', generate_password_hash('admin123'), 'admin')
        )
        print("Default admin created — username: admin | password: admin123")

    conn.commit()
    conn.close()


init_db()


# ─────────────────────────────────────────
# REGISTER  (always creates a student account)
# ─────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        if not username or not password:
            flash("All fields are required.", "danger")
            return redirect('/register')

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), 'student')
            )
            conn.commit()
        except sqlite3.IntegrityError:
            flash("Username already exists.", "danger")
            return redirect('/register')
        finally:
            conn.close()

        flash("Account created! Please sign in.", "success")
        return redirect('/login')

    return render_template('register.html')


# ─────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────

@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        if not username or not password:
            flash("Please fill in all fields.", "danger")
            return redirect('/login')

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id']  = user['id']
            session['username'] = user['username']
            session['role']     = user['role']
            return redirect('/dashboard')

        flash("Invalid username or password.", "danger")
        return redirect('/login')

    return render_template('login.html')


# ─────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db()

    if session['role'] == 'admin':
        total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        total_courses  = conn.execute("SELECT COUNT(DISTINCT course) FROM students").fetchone()[0]
        total_users    = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'student'").fetchone()[0]
        conn.close()

        return render_template('dashboard.html',
                               role='admin',
                               total_students=total_students,
                               total_courses=total_courses,
                               total_users=total_users)
    else:
        # Student — fetch their own record (may be None if not yet enrolled)
        student = conn.execute(
            "SELECT * FROM students WHERE user_id = ?", (session['user_id'],)
        ).fetchone()
        conn.close()

        return render_template('dashboard.html', role='student', student=student)


# ─────────────────────────────────────────
# ADD STUDENT  (admin only)
# ─────────────────────────────────────────

@app.route('/add_student', methods=['GET', 'POST'])
def add_student():
    if 'user_id' not in session:
        return redirect('/login')
    if session.get('role') != 'admin':
        flash("Access denied.", "danger")
        return redirect('/dashboard')

    conn = get_db()

    if request.method == 'POST':
        user_id = request.form.get('user_id', '').strip()
        name    = request.form['name'].strip()
        course  = request.form['course'].strip()
        score   = request.form.get('score', '').strip() or None

        if not user_id or not name or not course:
            flash("Student account, name and course are required.", "danger")
            return redirect('/add_student')

        # Verify user exists and is a student
        user = conn.execute(
            "SELECT * FROM users WHERE id = ? AND role = 'student'", (user_id,)
        ).fetchone()

        if not user:
            conn.close()
            flash("Selected user not found.", "danger")
            return redirect('/add_student')

        # Check not already enrolled
        existing = conn.execute(
            "SELECT id FROM students WHERE user_id = ?", (user_id,)
        ).fetchone()

        if existing:
            conn.close()
            flash(f"This student account is already enrolled.", "danger")
            return redirect('/add_student')

        # Use username as email for linking
        conn.execute(
            "INSERT INTO students (name, email, course, score, user_id) VALUES (?, ?, ?, ?, ?)",
            (name, user['username'], course, score, user_id)
        )
        conn.commit()
        conn.close()

        flash(f"Student '{name}' enrolled successfully.", "success")
        return redirect('/view_students')

    # GET — fetch unassigned student accounts for the dropdown
    # "unassigned" = student-role users who don't yet have a students row
    unassigned_users = conn.execute('''
        SELECT u.id, u.username
        FROM users u
        WHERE u.role = 'student'
          AND u.id NOT IN (SELECT user_id FROM students WHERE user_id IS NOT NULL)
        ORDER BY u.username
    ''').fetchall()
    conn.close()

    return render_template('add_student.html', unassigned_users=unassigned_users)


# ─────────────────────────────────────────
# VIEW STUDENTS
# ─────────────────────────────────────────

@app.route('/view_students')
def view_students():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db()

    if session['role'] == 'admin':
        students = conn.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    else:
        students = conn.execute(
            "SELECT * FROM students WHERE user_id = ?", (session['user_id'],)
        ).fetchall()

    conn.close()
    return render_template('view_students.html', students=students)


# ─────────────────────────────────────────
# EDIT STUDENT  (admin only)
# ─────────────────────────────────────────

@app.route('/edit_student/<int:id>', methods=['GET', 'POST'])
def edit_student(id):
    if 'user_id' not in session:
        return redirect('/login')
    if session.get('role') != 'admin':
        flash("Access denied.", "danger")
        return redirect('/dashboard')

    conn = get_db()

    if request.method == 'POST':
        name   = request.form['name'].strip()
        course = request.form['course'].strip()
        score  = request.form.get('score', '').strip() or None

        if not name or not course:
            flash("Name and course are required.", "danger")
            return redirect(f'/edit_student/{id}')

        conn.execute(
            "UPDATE students SET name=?, course=?, score=? WHERE id=?",
            (name, course, score, id)
        )
        conn.commit()
        conn.close()

        flash("Student updated successfully.", "success")
        return redirect('/view_students')

    student = conn.execute("SELECT * FROM students WHERE id = ?", (id,)).fetchone()
    conn.close()

    if not student:
        flash("Student not found.", "danger")
        return redirect('/view_students')

    return render_template('edit_student.html', student=student)


# ─────────────────────────────────────────
# DELETE STUDENT  (admin only)
# ─────────────────────────────────────────

@app.route('/delete/<int:id>')
def delete_student(id):
    if 'user_id' not in session:
        return redirect('/login')
    if session.get('role') != 'admin':
        flash("Access denied.", "danger")
        return redirect('/dashboard')

    conn = get_db()
    conn.execute("DELETE FROM students WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    flash("Student record deleted.", "success")
    return redirect('/view_students')


# ─────────────────────────────────────────
# CHANGE CREDENTIALS  (admin only)
# ─────────────────────────────────────────

@app.route('/change_credentials', methods=['GET', 'POST'])
def change_credentials():
    if 'user_id' not in session:
        return redirect('/login')
    if session.get('role') != 'admin':
        flash("Access denied.", "danger")
        return redirect('/dashboard')

    if request.method == 'POST':
        current_password = request.form.get('current_password', '').strip()
        new_username     = request.form.get('new_username', '').strip()
        new_password     = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        # Verify current password
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE id = ?", (session['user_id'],)
        ).fetchone()

        if not user or not check_password_hash(user['password'], current_password):
            conn.close()
            flash("Current password is incorrect.", "danger")
            return redirect('/change_credentials')

        # Nothing to change?
        if not new_username and not new_password:
            conn.close()
            flash("No changes were made — provide a new username or password.", "warning")
            return redirect('/change_credentials')

        # Password confirmation check
        if new_password and new_password != confirm_password:
            conn.close()
            flash("New passwords do not match.", "danger")
            return redirect('/change_credentials')

        # Build the update
        updates = []
        params  = []

        if new_username:
            # Check uniqueness
            taken = conn.execute(
                "SELECT id FROM users WHERE username = ? AND id != ?",
                (new_username, session['user_id'])
            ).fetchone()
            if taken:
                conn.close()
                flash("That username is already taken.", "danger")
                return redirect('/change_credentials')
            updates.append("username = ?")
            params.append(new_username)

        if new_password:
            updates.append("password = ?")
            params.append(generate_password_hash(new_password))

        params.append(session['user_id'])
        conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()
        conn.close()

        # Update session username if it changed
        if new_username:
            session['username'] = new_username

        flash("Credentials updated successfully.", "success")
        return redirect('/change_credentials')

    return render_template('change_credentials.html')


# ─────────────────────────────────────────
# LOGOUT
# ─────────────────────────────────────────

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ─────────────────────────────────────────
# RUN
# ─────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True)