
import os
import pymysql
from flask import Blueprint, render_template, redirect, url_for, session, flash, request
from .helpers import get_db, hash_password, verify_password, current_user

bp = Blueprint('auth', __name__)
@bp.route('/')
def index():
    if current_user():
        role = current_user()['role']
        if role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif role == 'hr':
            return redirect(url_for('hr.dashboard'))
        else:
            return redirect(url_for('employee.dashboard'))
    return render_template('login.html')


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        password = request.form.get('password','')
        role = request.form.get('role','employee')
        if role not in ('admin','hr','employee'):
            role = 'employee'

        pw_hash = hash_password(password)
        with get_db() as conn, conn.cursor() as cur:
            try:
                cur.execute("INSERT INTO users (username, password_hash, role) VALUES (%s,%s,%s)",
                            (username, pw_hash, role))
                user_id = cur.lastrowid

                if role == 'employee':
                    from .helpers import wrap_with_app_master_key
                    emp_key = os.urandom(32)
                    body, nonce, tag = wrap_with_app_master_key(emp_key)
                    cur.execute("INSERT INTO employee_keys (emp_user_id, wrapped_key, nonce, auth_tag) VALUES (%s,%s,%s,%s)",
                                (user_id, body, nonce, tag))
                    cur.execute("INSERT INTO employee_records (emp_user_id) VALUES (%s)", (user_id,))
                elif role == 'hr':
                    from .helpers import wrap_with_app_master_key
                    hr_key = os.urandom(32)
                    body, nonce, tag = wrap_with_app_master_key(hr_key)
                    cur.execute("INSERT INTO hr_keys (hr_user_id, wrapped_key, nonce, auth_tag) VALUES (%s,%s,%s,%s)",
                                (user_id, body, nonce, tag))
                    cur.execute("INSERT INTO hr_records (hr_user_id) VALUES (%s)", (user_id,))

                flash("User registered successfully.", "success")
            except pymysql.err.IntegrityError:
                flash("Username already exists.", "danger")
                return render_template('register.html')
        return redirect(url_for('auth.login'))
    return render_template('register.html')


@bp.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        password = request.form.get('password','')
        with get_db() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username=%s", (username,))
            row = cur.fetchone()
            if not row or not verify_password(password, row['password_hash']):
                flash("Invalid credentials.", "danger")
                return render_template('login.html')
            session['user'] = {'id': row['id'], 'username': row['username'], 'role': row['role']}
            return redirect(url_for('auth.index'))
    return render_template('login.html')


@bp.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('auth.login'))
