from flask import redirect
from functools import wraps
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, session, url_for
app = Flask(__name__)
app.secret_key = "supersecretkey"
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    ''')
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        admin_password = generate_password_hash("admin123")
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                       ("admin", admin_password, "admin"))   
    conn.commit()
    conn.close()

init_db()
@app.route('/')
def home():
    return redirect('/login')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT password, role FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[0], password):
            session['username'] = username
            session['role'] = user[1]
            return redirect('/dashboard')
        else:
            return "Invalid Credentials"

    return render_template('login.html')
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])
        role = "user"

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        try:
            cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                           (username, password, role))
            conn.commit()
        except:
            return "Username already exists"

        conn.close()
        return redirect('/login')

    return render_template('register.html')
def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'username' not in session:
            return redirect('/login')
        if session.get('role') != 'admin':
            return "Access Denied"
        return f(*args, **kwargs)
    return wrapper
@app.route('/make_admin/<username>')
@admin_required
def make_admin(username):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET role='admin' WHERE username=?", (username,))
    conn.commit()
    conn.close()
    return redirect('/admin')
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect('/login')
    return render_template('dashboard.html',
                           username=session['username'],
                           role=session['role'])
@app.route('/admin')
@admin_required
def admin():
    if 'username' not in session:
        return redirect('/login')

    if session.get('role') != 'admin':
        return "Access Denied"

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("SELECT username, role FROM users")
    all_users = cursor.fetchall()

    conn.close()

    return render_template('admin.html', users=all_users)
@app.route('/delete/<username>')
@admin_required
def delete_user(username):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()
    conn.close()
    return redirect('/admin')
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')
if __name__ == '__main__':
    app.run(debug=True)