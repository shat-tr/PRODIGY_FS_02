from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

# Set up app
app = Flask(__name__)
app.secret_key = "your_secret_key"

# DB SETUP
def init_db():
    if not os.path.exists("employees.db"):
        conn = sqlite3.connect("employees.db")
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, 
                        username TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL,
                        role TEXT NOT NULL CHECK(role in ('employee','admin'))
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS employees (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        position TEXT,
                        salary REAL
        )''')
        conn.commit(); conn.close()

init_db()

# AUTH HELPERS
def get_user(username):
    conn = sqlite3.connect("employees.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = c.fetchone()
    conn.close()
    return user

# ROUTES
@app.route("/")
def index():
    if "username" in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = get_user(request.form['username'])
        if not user:
            flash("Not signed up? Please sign up first.")
            return redirect(url_for("signup"))
        if check_password_hash(user[2], request.form['password']):
            session['username'] = user[1]
            session['role'] = user[3]
            return redirect(url_for("dashboard"))
        else:
            flash("Incorrect password.")
    return render_template("login.html")

@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        username = request.form['username']
        password = generate_password_hash(request.form['password'])
        role = request.form['role']
        if get_user(username):
            flash("Username already exists.")
            return redirect(url_for("signup"))
        conn = sqlite3.connect("employees.db")
        c = conn.cursor()
        c.execute("INSERT INTO users (username,password,role) VALUES (?,?,?)", (username,password,role))
        conn.commit(); conn.close()
        flash("Signup successful! Please sign in.")
        return redirect(url_for("login"))
    return render_template("signup.html")

@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for('login'))
    return render_template("dashboard.html", username=session['username'], role=session['role'])

@app.route("/employees")
def employee_list():
    if "username" not in session or session.get('role') != "admin":
        return render_template("error.html", message="Admin access required.")
    conn = sqlite3.connect("employees.db")
    c = conn.cursor()
    c.execute("SELECT * FROM employees")
    employees = c.fetchall()
    conn.close()
    return render_template("employee_list.html", employees=employees)

@app.route("/employee/add", methods=["GET","POST"])
def employee_add():
    if "username" not in session or session.get('role') != "admin":
        return render_template("error.html", message="Admin access required.")
    if request.method == "POST":
        name = request.form['name']
        position = request.form['position']
        salary = request.form['salary']
        conn = sqlite3.connect("employees.db")
        c = conn.cursor()
        c.execute("INSERT INTO employees (name,position,salary) VALUES (?,?,?)", (name,position,salary))
        conn.commit(); conn.close()
        return redirect(url_for('employee_list'))
    return render_template("employee_form.html", action="Add")

@app.route('/employee/edit/<int:id>', methods=['GET','POST'])
def employee_edit(id):
    if "username" not in session or session.get('role') != "admin":
        return render_template("error.html", message="Admin access required.")
    conn = sqlite3.connect("employees.db")
    c = conn.cursor()
    c.execute("SELECT * FROM employees WHERE id=?", (id,))
    employee = c.fetchone()
    if request.method == 'POST':
        name = request.form['name']
        position = request.form['position']
        salary = request.form['salary']
        c.execute("UPDATE employees SET name=?, position=?, salary=? WHERE id=?", (name, position, salary, id))
        conn.commit()
        conn.close()
        return redirect(url_for('employee_list'))
    conn.close()
    return render_template("employee_form.html", action="Edit", employee=employee)

@app.route('/employee/delete/<int:id>', methods=['POST'])
def employee_delete(id):
    if "username" not in session or session.get('role') != "admin":
        return render_template("error.html", message="Admin access required.")
    conn = sqlite3.connect("employees.db")
    c = conn.cursor()
    c.execute("DELETE FROM employees WHERE id=?", (id,))
    conn.commit(); conn.close()
    return redirect(url_for('employee_list'))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == "__main__":
    app.run(debug=True)
