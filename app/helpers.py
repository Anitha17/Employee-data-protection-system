
import os
import secrets
import hmac
import bcrypt
import pymysql
from flask import session, redirect, url_for, flash, request, jsonify, render_template, current_app
from functools import wraps
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def get_db():
    """Get database connection"""
    return pymysql.connect(
        host=current_app.config['MYSQL_HOST'],
        port=current_app.config['MYSQL_PORT'],
        user=current_app.config['MYSQL_USER'],
        password=current_app.config['MYSQL_PASSWORD'],
        database=current_app.config['MYSQL_DB'],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

def current_user():
    return session.get('user')

def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect(url_for('auth.login'))
            if role and user['role'] != role:
                flash("Unauthorized", "danger")
                return redirect(url_for('auth.index'))
            return fn(*args, **kwargs)
        return wrapper
    return decorator

def hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())

def verify_password(password: str, hashed: bytes) -> bool:
    return bcrypt.checkpw(password.encode(), hashed)

def aesgcm_encrypt(key: bytes, plaintext: bytes, aad: bytes = b""):
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ct = aesgcm.encrypt(nonce, plaintext, aad)
    tag = ct[-16:]
    body = ct[:-16]
    return body, nonce, tag

def aesgcm_decrypt(key: bytes, body: bytes, nonce: bytes, tag: bytes, aad: bytes = b""):
    aesgcm = AESGCM(key)
    ct = body + tag
    pt = aesgcm.decrypt(nonce, ct, aad)
    return pt

def wrap_with_app_master_key(plain_key: bytes):
    body, nonce, tag = aesgcm_encrypt(
        current_app.config['APP_MASTER_KEY'],plain_key,aad=b"emp_key_wrap"
    )
    return body, nonce, tag

def unwrap_with_app_master_key(body: bytes, nonce: bytes, tag: bytes):
    return aesgcm_decrypt(
        current_app.config['APP_MASTER_KEY'],body,nonce,tag,aad=b"emp_key_wrap"
    )

def generate_csrf_token():
    token = session.get('csrf_token')
    if not token:
        token = secrets.token_hex(32)
        session['csrf_token'] = token
    return token

def inject_csrf_token():
    return {'csrf_token': lambda: generate_csrf_token()}

def set_csrf_cookie(resp):
    token = session.get('csrf_token') or generate_csrf_token()
    resp.set_cookie('csrf_token',token,httponly=False,samesite='Lax',secure=False)
    return resp

def validate_csrf():
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        session_token = session.get('csrf_token') or ''
        header_token = request.headers.get('X-CSRF-Token') or request.headers.get('X-CSRFToken')
        form_token = request.form.get('csrf_token') if request.form else None
        candidate = header_token or form_token
        if not candidate:
            return jsonify({'error': 'CSRF token missing. Please refresh the page and try again.'}), 400
        if not hmac.compare_digest(str(candidate), str(session_token)):
            return jsonify({'error': 'CSRF token invalid. Please refresh the page and try again.'}), 400
