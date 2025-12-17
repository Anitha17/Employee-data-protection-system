
import pymysql
from flask import Blueprint, render_template, request, jsonify
from .helpers import get_db, login_required, current_user, unwrap_with_app_master_key, aesgcm_decrypt, aesgcm_encrypt
bp = Blueprint('admin', __name__)

@bp.route('/')
@login_required(role='admin')
def dashboard():
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, username, created_at FROM users WHERE role='admin' ORDER BY id DESC")
        admins = cur.fetchall()

        cur.execute("SELECT id, username, created_at FROM users WHERE role='hr' ORDER BY id DESC")
        hrs = cur.fetchall()

        cur.execute("SELECT id, username, created_at FROM users WHERE role='employee' ORDER BY id DESC")
        emps = cur.fetchall()

    return render_template('admin_dashboard.html', admins=admins, hrs=hrs, emps=emps)


@bp.route('/api/assign', methods=['POST'])
@login_required(role='admin')
def api_assign_hr():
    """Assign HR to Employee"""
    data = request.get_json(force=True)
    hr_id = int(data['hr_user_id'])
    emp_id = int(data['emp_user_id'])
    with get_db() as conn, conn.cursor() as cur:
        try:
            cur.execute("INSERT INTO hr_employee_map (hr_user_id, emp_user_id) VALUES (%s,%s)", (hr_id, emp_id))
        except pymysql.err.IntegrityError:
            pass
    return jsonify({"status":"ok"})


@bp.route('/api/employee/<int:emp_user_id>', methods=['GET'])
@login_required(role='admin')
def api_admin_view_employee(emp_user_id):
    """Show Employee Details in Admin DB"""
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT name_ct, name_nonce, name_tag, salary_ct, salary_nonce, salary_tag, contact_ct, contact_nonce, contact_tag, aadhar_ct, aadhar_nonce, aadhar_tag FROM employee_records WHERE emp_user_id=%s", (emp_user_id,))
        rec = cur.fetchone()
        if not rec:
            return jsonify({"error":"Not found"}), 404

        cur.execute("SELECT wrapped_key, nonce, auth_tag FROM employee_keys WHERE emp_user_id=%s", (emp_user_id,))
        krow = cur.fetchone()
        emp_key = unwrap_with_app_master_key(krow['wrapped_key'], krow['nonce'], krow['auth_tag'])

        def dec(ct, n, t): return aesgcm_decrypt(emp_key, ct, n, t).decode() if ct else None

        return jsonify({
            "name": dec(rec['name_ct'], rec['name_nonce'], rec['name_tag']),
            "salary": dec(rec['salary_ct'], rec['salary_nonce'], rec['salary_tag']),
            "contact": dec(rec['contact_ct'], rec['contact_nonce'], rec['contact_tag']),
            "aadhar": dec(rec['aadhar_ct'], rec['aadhar_nonce'], rec['aadhar_tag']),
        })


@bp.route('/api/hr/<int:hr_user_id>', methods=['GET'])
@login_required(role='admin')
def api_admin_get_hr(hr_user_id):
    """Show HR details in Admin DB"""
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT name_ct, name_nonce, name_tag, contact_ct, contact_nonce, contact_tag, salary_ct, salary_nonce, salary_tag FROM hr_records WHERE hr_user_id=%s", (hr_user_id,))
        rec = cur.fetchone()
        if not rec:
            return jsonify({"error": "Not found"}), 404

        cur.execute("SELECT wrapped_key, nonce, auth_tag FROM hr_keys WHERE hr_user_id=%s", (hr_user_id,))
        krow = cur.fetchone()
        hr_key = unwrap_with_app_master_key(krow['wrapped_key'], krow['nonce'], krow['auth_tag'])

        def dec(ct, n, t): return aesgcm_decrypt(hr_key, ct, n, t).decode() if ct else None

        return jsonify({
            "name": dec(rec['name_ct'], rec['name_nonce'], rec['name_tag']),
            "contact": dec(rec['contact_ct'], rec['contact_nonce'], rec['contact_tag']),
            "salary": dec(rec['salary_ct'], rec['salary_nonce'], rec['salary_tag']),
        })


@bp.route('/api/hr/<int:hr_user_id>', methods=['POST'])
@login_required(role='admin')
def api_admin_update_hr(hr_user_id):
    """Update HR Details"""
    data = request.get_json(force=True)
    name = data.get("name")
    contact = data.get("contact")
    salary = data.get("salary")

    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT wrapped_key, nonce, auth_tag FROM hr_keys WHERE hr_user_id=%s", (hr_user_id,))
        krow = cur.fetchone()
        if not krow:
            return jsonify({"error":"No key"}), 400
        hr_key = unwrap_with_app_master_key(krow['wrapped_key'], krow['nonce'], krow['auth_tag'])

        def enc(val: str):
            body, nonce, tag = aesgcm_encrypt(hr_key, val.encode())
            return body, nonce, tag

        sets, vals = [], []
        for col, val in [("name", name), ("contact", contact), ("salary", salary)]:
            if val is not None:
                ct, n, t = enc(val)
                sets += [f"{col}_ct=%s", f"{col}_nonce=%s", f"{col}_tag=%s"]
                vals += [ct, n, t]

        if sets:
            vals.append(hr_user_id)
            sql = "UPDATE hr_records SET " + ", ".join(sets) + " WHERE hr_user_id=%s"
            cur.execute(sql, vals)

    return jsonify({"status":"ok"})
