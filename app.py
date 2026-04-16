from flask import Flask, render_template, request, redirect, session, flash
from itsdangerous import URLSafeTimedSerializer
import mysql.connector
import smtplib
from email.message import EmailMessage
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'abcd_1234'

serializer = URLSafeTimedSerializer(app.secret_key)

# ---------- EMAIL ----------
def send_email(to_email, subject, body):
    try:
        sender_email = "saladinagaraghu40398@gmail.com"
        sender_password = "qhhp bxst taiy uonj"

        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = sender_email
        msg['To'] = to_email

        msg.set_content("Open in HTML supported email client.")
        msg.add_alternative(body, subtype='html')

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()

    except Exception as e:
        print("EMAIL ERROR:", e)


# ---------- DB ----------
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="raghudares@420",
        database="ems"
    )


# ---------- AUTH ----------
def is_logged_in():
    return 'user_id' in session

def is_admin():
    return session.get('role') == 'admin'


# ---------- HOME ----------
@app.route('/')
def home():
    return redirect('/login')


# ---------- LOGIN (FIXED) ----------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user WHERE email=%s", (email,))
        user = cursor.fetchone()
        conn.close()

        if user:
            db_password = user[2]

            # ✅ HANDLE BOTH HASHED + PLAIN PASSWORDS
            if (
                (db_password.startswith('pbkdf2:') and check_password_hash(db_password, password))
                or (db_password == password)
            ):
                if user[4] == 0:
                    flash("Please verify your email first!", "warning")
                    return redirect('/login')

                session['user_id'] = user[0]
                session['role'] = user[3]
                flash("Login successful!", "success")
                return redirect('/dashboard')

        flash("Invalid email or password", "danger")
        return redirect('/login')

    return render_template('login.html')


# ---------- REGISTER ----------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM user WHERE email=%s", (email,))
        if cursor.fetchone():
            conn.close()
            flash("Email already exists!", "danger")
            return redirect('/register')

        cursor.execute(
            "INSERT INTO user (email,password,role,is_verified) VALUES (%s,%s,%s,%s)",
            (email, password, 'user', 0)
        )
        conn.commit()
        conn.close()

        token = serializer.dumps(email, salt='email-confirm')
        link = f"http://127.0.0.1:5000/verify/{token}"

        send_email(email, "Verify Email",
                   f"<h3>Click below to verify:</h3><a href='{link}'>Verify Email</a>")

        flash("Verification email sent!", "info")
        return redirect('/login')

    return render_template('register.html')


# ---------- VERIFY ----------
@app.route('/verify/<token>')
def verify_email(token):
    try:
        email = serializer.loads(token, salt='email-confirm', max_age=3600)

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE user SET is_verified=1 WHERE email=%s", (email,))
        conn.commit()
        conn.close()

        flash("Email verified successfully!", "success")
    except:
        flash("Invalid or expired link!", "danger")

    return redirect('/login')


# ---------- DASHBOARD ----------
@app.route('/dashboard')
def dashboard():
    if not is_logged_in():
        return redirect('/login')

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM employee")
    data = cursor.fetchall()
    conn.close()

    return render_template('dashboard.html', employees=data)


# ---------- ADD ----------
@app.route('/add', methods=['GET','POST'])
def add():
    if not is_logged_in() or not is_admin():
        return redirect('/dashboard')

    if request.method == 'POST':
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO employee (name,dept,salary) VALUES (%s,%s,%s)",
            (request.form['name'], request.form['dept'], request.form['salary'])
        )
        conn.commit()
        conn.close()

        flash("Employee added!", "success")
        return redirect('/dashboard')

    return render_template('add.html')


# ---------- EDIT ----------
@app.route('/edit/<int:id>', methods=['GET','POST'])
def edit(id):
    if not is_logged_in() or not is_admin():
        return redirect('/dashboard')

    conn = get_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        cursor.execute(
            "UPDATE employee SET name=%s, dept=%s, salary=%s WHERE id=%s",
            (request.form['name'], request.form['dept'], request.form['salary'], id)
        )
        conn.commit()
        conn.close()

        flash("Updated!", "info")
        return redirect('/dashboard')

    cursor.execute("SELECT * FROM employee WHERE id=%s", (id,))
    emp = cursor.fetchone()
    conn.close()

    return render_template('edit.html', e=emp)


# ---------- DELETE ----------
@app.route('/delete/<int:id>')
def delete(id):
    if not is_logged_in() or not is_admin():
        return redirect('/dashboard')

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM employee WHERE id=%s", (id,))
    conn.commit()
    conn.close()

    flash("Deleted!", "danger")
    return redirect('/dashboard')


# ---------- CONTACT (FIXED) ----------
@app.route('/contact', methods=['GET','POST'])
def contact():
    conn = get_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        cursor.execute(
            "INSERT INTO contact (name,phone,email,reason) VALUES (%s,%s,%s,%s)",
            (request.form['name'], request.form['phone'],
             request.form['email'], request.form['reason'])
        )
        conn.commit()
        flash("Message sent!", "success")

    messages = []
    if is_admin():
        cursor.execute("SELECT * FROM contact")
        messages = cursor.fetchall()

    conn.close()
    return render_template('contact.html', messages=messages)


# ---------- ABOUT ----------
@app.route('/about')
def about():
    return render_template('about.html')


# ---------- FORGOT ----------
@app.route('/forgot', methods=['GET','POST'])
def forgot():
    if request.method == 'POST':
        email = request.form['email']

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user WHERE email=%s", (email,))
        user = cursor.fetchone()
        conn.close()

        if not user:
            flash("Email not found!", "danger")
            return redirect('/forgot')

        token = serializer.dumps(email, salt='reset-password')
        link = f"http://127.0.0.1:5000/reset/{token}"

        send_email(email, "Reset Password",
                   f"<a href='{link}'>Reset Password</a>")

        flash("Reset link sent!", "info")
        return redirect('/login')

    return render_template('forgot.html')


# ---------- RESET ----------
@app.route('/reset/<token>', methods=['GET','POST'])
def reset(token):
    try:
        email = serializer.loads(token, salt='reset-password', max_age=3600)

        if request.method == 'POST':
            password = generate_password_hash(request.form['password'])

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE user SET password=%s WHERE email=%s",
                (password, email)
            )
            conn.commit()
            conn.close()

            flash("Password updated!", "success")
            return redirect('/login')

        return render_template('reset.html')

    except:
        flash("Invalid or expired link!", "danger")
        return redirect('/login')


# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ---------- RUN ----------
if __name__ == '__main__':
    app.run(debug=True)