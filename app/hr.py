
import pymysql
from flask import Blueprint, render_template, request, jsonify
from .helpers import get_db, login_required, current_user, unwrap_with_app_master_key, aesgcm_decrypt, aesgcm_encrypt
bp = Blueprint('hr', __name__)

@bp.route('/')
@login_required(role='hr')
def dashboard():
    hr_id = current_user()['id']
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT u.id as emp_user_id, u.username
            FROM hr_employee_map m
            JOIN users u ON u.id = m.emp_user_id
            WHERE m.hr_user_id=%s
        """, (hr_id,))
        employees = cur.fetchall()
    return render_template('hr_dashboard.html', employees=employees)


@bp.route('/api/me', methods=['GET'])
@login_required(role='hr')
def api_hr_me():
    hr_id = current_user()['id']
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT name_ct, name_nonce, name_tag,
                   contact_ct, contact_nonce, contact_tag,
                   salary_ct, salary_nonce, salary_tag
            FROM hr_records WHERE hr_user_id=%s
        """, (hr_id,))
        rec = cur.fetchone()
        if not rec:
            return jsonify({"error": "Not found"}), 404

        cur.execute("SELECT wrapped_key, nonce, auth_tag FROM hr_keys WHERE hr_user_id=%s", (hr_id,))
        krow = cur.fetchone()
        if not krow:
            return jsonify({"error": "No key"}), 400
        hr_key = unwrap_with_app_master_key(krow['wrapped_key'], krow['nonce'], krow['auth_tag'])

        def dec(ct, n, t): return aesgcm_decrypt(hr_key, ct, n, t).decode() if ct else None

        return jsonify({
            "name": dec(rec['name_ct'], rec['name_nonce'], rec['name_tag']),
            "contact": dec(rec['contact_ct'], rec['contact_nonce'], rec['contact_tag']),
            "salary": dec(rec['salary_ct'], rec['salary_nonce'], rec['salary_tag']),
            "username": current_user()['username']
        })


@bp.route('/api/me', methods=['POST'])
@login_required(role='hr')
def api_hr_update_me():
    hr_id = current_user()['id']
    data = request.get_json(force=True)
    name = data.get("name")
    contact = data.get("contact")
    salary = data.get("salary")

    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT wrapped_key, nonce, auth_tag FROM hr_keys WHERE hr_user_id=%s", (hr_id,))
        krow = cur.fetchone()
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
            vals.append(hr_id)
            sql = "UPDATE hr_records SET " + ", ".join(sets) + " WHERE hr_user_id=%s"
            cur.execute(sql, vals)

    return jsonify({"status":"ok"})


@bp.route('/api/employees', methods=['GET'])
@login_required(role='hr')
def api_hr_list_employees():
    hr_id = current_user()['id']
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT u.id as emp_user_id, u.username
            FROM hr_employee_map m
            JOIN users u ON u.id = m.emp_user_id
            WHERE m.hr_user_id=%s
        """, (hr_id,))
        rows = cur.fetchall()
    return jsonify(rows)


@bp.route('/api/employee/<int:emp_user_id>', methods=['GET'])
@login_required(role='hr')
def api_hr_get_employee(emp_user_id):
    hr_id = current_user()['id']
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM hr_employee_map WHERE hr_user_id=%s AND emp_user_id=%s", (hr_id, emp_user_id))
        assigned = cur.fetchone()

        if not assigned:
            return jsonify({
                "name": "******",
                "salary": "******",
                "contact": "******",
                "aadhar": "******",
                "warning": "You are not the assigned HR."
            })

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


@bp.route('/api/employee/<int:emp_user_id>', methods=['POST'])
@login_required(role='hr')
def api_hr_update_employee(emp_user_id):
    hr_id = current_user()['id']
    data = request.get_json(force=True)
    name = data.get("name")
    contact = data.get("contact")
    salary = data.get("salary")
    aadhar = data.get("aadhar")

    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM hr_employee_map WHERE hr_user_id=%s AND emp_user_id=%s", (hr_id, emp_user_id))
        assigned = cur.fetchone()
        if not assigned:
            return jsonify({"error": "You are not assigned to this employee"}), 403

        cur.execute("SELECT wrapped_key, nonce, auth_tag FROM employee_keys WHERE emp_user_id=%s", (emp_user_id,))
        krow = cur.fetchone()
        if not krow:
            return jsonify({"error": "No key"}), 400
        emp_key = unwrap_with_app_master_key(krow['wrapped_key'], krow['nonce'], krow['auth_tag'])

        def enc(val: str):
            body, nonce, tag = aesgcm_encrypt(emp_key, val.encode())
            return body, nonce, tag
        sets, vals = [], []
        for col, val in [("name", name), ("contact", contact), ("salary", salary), ("aadhar", aadhar)]:
            if val is not None:
                ct, n, t = enc(val)
                sets += [f"{col}_ct=%s", f"{col}_nonce=%s", f"{col}_tag=%s"]
                vals += [ct, n, t]

        if sets:
            vals.append(emp_user_id)
            sql = "UPDATE employee_records SET " + ", ".join(sets) + " WHERE emp_user_id=%s"
            cur.execute(sql, vals)

    return jsonify({"status": "ok"})


@bp.route('/api/other_employees', methods=['GET'])
@login_required(role='hr')
def api_hr_list_other_employees():
    hr_id = current_user()['id']
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT u.id as emp_user_id, u.username
            FROM users u
            WHERE u.role='employee'
              AND u.id NOT IN (
                SELECT emp_user_id FROM hr_employee_map WHERE hr_user_id=%s
              )
        """, (hr_id,))
        rows = cur.fetchall()
    return jsonify(rows)
