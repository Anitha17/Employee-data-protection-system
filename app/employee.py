
from flask import Blueprint, render_template, request, jsonify
from .helpers import get_db, login_required, current_user, unwrap_with_app_master_key, aesgcm_decrypt, aesgcm_encrypt

bp = Blueprint('employee', __name__)
@bp.route('/')
@login_required(role='employee')
def dashboard():
    emp_id = current_user()['id']
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT name_ct, name_nonce, name_tag,
                   salary_ct, salary_nonce, salary_tag,
                   contact_ct, contact_nonce, contact_tag,
                   aadhar_ct, aadhar_nonce, aadhar_tag
            FROM employee_records WHERE emp_user_id=%s
        """, (emp_id,))
        rec = cur.fetchone()

        name = salary = contact = aadhar = None
        if rec and rec['name_ct']:
            cur.execute("SELECT wrapped_key, nonce, auth_tag FROM employee_keys WHERE emp_user_id=%s", (emp_id,))
            krow = cur.fetchone()
            emp_key = unwrap_with_app_master_key(krow['wrapped_key'], krow['nonce'], krow['auth_tag'])

            def dec(ct, n, t): return aesgcm_decrypt(emp_key, ct, n, t).decode()

            name = dec(rec['name_ct'], rec['name_nonce'], rec['name_tag']) if rec['name_ct'] else None
            salary = dec(rec['salary_ct'], rec['salary_nonce'], rec['salary_tag']) if rec['salary_ct'] else None
            contact = dec(rec['contact_ct'], rec['contact_nonce'], rec['contact_tag']) if rec['contact_ct'] else None
            aadhar = dec(rec['aadhar_ct'], rec['aadhar_nonce'], rec['aadhar_tag']) if rec['aadhar_ct'] else None

    return render_template('employee_dashboard.html', name=name, salary=salary, contact=contact, aadhar=aadhar)


@bp.route('/api/me', methods=['POST'])
@login_required(role='employee')
def api_employee_update_me():
    emp_id = current_user()['id']
    data = request.get_json(force=True)
    name = data.get("name")
    salary = data.get("salary")
    contact = data.get("contact")
    aadhar = data.get("aadhar")

    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT wrapped_key, nonce, auth_tag FROM employee_keys WHERE emp_user_id=%s", (emp_id,))
        krow = cur.fetchone()
        emp_key = unwrap_with_app_master_key(krow['wrapped_key'], krow['nonce'], krow['auth_tag'])

        def enc(val: str):
            body, nonce, tag = aesgcm_encrypt(emp_key, val.encode())
            return body, nonce, tag

        sets, vals = [], []
        for col, val in [("name", name), ("salary", salary), ("contact", contact), ("aadhar", aadhar)]:
            if val is not None:
                ct, n, t = enc(val)
                sets += [f"{col}_ct=%s", f"{col}_nonce=%s", f"{col}_tag=%s"]
                vals += [ct, n, t]
        if sets:
            vals.append(emp_id)
            sql = "UPDATE employee_records SET " + ", ".join(sets) + " WHERE emp_user_id=%s"
            cur.execute(sql, vals)

    return jsonify({"status":"ok"})
