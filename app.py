from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
import random
import smtplib
from email.message import EmailMessage
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "secret123"

# ---------- DB ----------
def get_db():
    return sqlite3.connect("ems.db")

# ---------- EMAIL ----------
def send_email(to, subject, body):
    sender = "saladinagaraghu40398@gmail.com"
    password = "unvi xqst ewqr dvkx"

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = sender
    msg['To'] = to
    msg.set_content(body)

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        print("Email error:", e)

# ---------- HOME ----------
@app.route('/')
def home():
    return redirect('/login')

# ---------- REGISTER WITH OTP ----------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM user WHERE email=?", (email,))
        if cur.fetchone():
            flash("Email already exists", "danger")
            return redirect('/register')

        otp = str(random.randint(100000, 999999))
        session['otp'] = otp
        session['temp_user'] = (email, password)

        send_email(email, "OTP Verification", f"Your OTP is: {otp}")

        flash("OTP sent to your email", "info")
        return redirect('/verify-otp')

    return render_template('register.html')

# ---------- VERIFY OTP ----------
@app.route('/verify-otp', methods=['GET','POST'])
def verify_otp():
    if request.method == 'POST':
        if request.form['otp'] == session.get('otp'):
            email, password = session.get('temp_user')

            conn = get_db()
            conn.execute("INSERT INTO user(email,password,role,is_verified) VALUES(?,?,?,?)",
                         (email, password, 'user', 1))
            conn.commit()
            conn.close()

            session.pop('otp', None)
            session.pop('temp_user', None)

            flash("Registration successful!", "success")
            return redirect('/login')
        else:
            flash("Invalid OTP", "danger")

    return render_template('verify_otp.html')

# ---------- LOGIN ----------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM user WHERE email=?", (email,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['role'] = user[3]
            return redirect('/dashboard')

        flash("Invalid email or password", "danger")

    return render_template('login.html')

# ---------- DASHBOARD ----------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    search = request.args.get('search')

    conn = get_db()
    cur = conn.cursor()

    if search:
        cur.execute("SELECT * FROM employee WHERE name LIKE ?", ('%'+search+'%',))
    else:
        cur.execute("SELECT * FROM employee")

    data = cur.fetchall()
    conn.close()

    employees = [{"id":e[0],"name":e[1],"dept":e[2],"salary":e[3]} for e in data]

    return render_template('dashboard.html', employees=employees, show_search=True)

# ---------- ADD ----------
@app.route('/add', methods=['GET','POST'])
def add():
    if request.method == 'POST':
        conn = get_db()
        conn.execute("INSERT INTO employee(name,dept,salary) VALUES(?,?,?)",
                     (request.form['name'],request.form['dept'],request.form['salary']))
        conn.commit()
        conn.close()
        return redirect('/dashboard')

    return render_template('add.html')

# ---------- EDIT ----------
@app.route('/edit/<int:id>', methods=['GET','POST'])
def edit(id):
    conn = get_db()
    cur = conn.cursor()

    if request.method == 'POST':
        conn.execute("UPDATE employee SET name=?,dept=?,salary=? WHERE id=?",
                     (request.form['name'],request.form['dept'],request.form['salary'],id))
        conn.commit()
        conn.close()
        return redirect('/dashboard')

    cur.execute("SELECT * FROM employee WHERE id=?", (id,))
    e = cur.fetchone()
    conn.close()

    emp = {"id":e[0],"name":e[1],"dept":e[2],"salary":e[3]}
    return render_template('edit.html', e=emp)

# ---------- DELETE ----------
@app.route('/delete/<int:id>')
def delete(id):
    conn = get_db()
    conn.execute("DELETE FROM employee WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/dashboard')

# ---------- CONTACT ----------
@app.route('/contact', methods=['GET','POST'])
def contact():
    if request.method == 'POST':
        conn = get_db()
        conn.execute("INSERT INTO contact(name,email,reason) VALUES(?,?,?)",
                     (request.form['name'],request.form['email'],request.form['reason']))
        conn.commit()
        conn.close()

        flash("Message sent successfully!", "success")

    return render_template('contact.html')

# ---------- ABOUT ----------
@app.route('/about')
def about():
    return render_template('about.html')

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)