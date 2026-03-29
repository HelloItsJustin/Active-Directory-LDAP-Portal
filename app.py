from flask import Flask, jsonify, request
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from datetime import timedelta, datetime
import atexit
from config import Config
from api_routes import api
from logger import log_auth, log_error, log_audit
import psycopg2
import psycopg2.extras
import ldap as ldap_lib
from ldap.filter import escape_filter_chars

app = Flask(__name__)
app.config['JWT_SECRET_KEY'] = Config.SECRET_KEY
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=Config.TOKEN_EXPIRY_HOURS)
CORS(app)
jwt = JWTManager(app)
app.register_blueprint(api, url_prefix='/api')

log_audit('system', 'APP_START', 'LDAP Portal application started')

from sync_engine import start_delta_scheduler
import threading
threading.Thread(target=start_delta_scheduler, daemon=True).start()

def log_audit_db(username, action, details):
    try:
        db = psycopg2.connect(
            host=Config.DB_HOST, database=Config.DB_NAME,
            user=Config.DB_USER, password=Config.DB_PASSWORD
        )
        cur = db.cursor()
        cur.execute("""
            INSERT INTO audit_logs (username, action, details, timestamp)
            VALUES (%s, %s, %s, %s)
        """, (username, action, details, datetime.now()))
        db.commit()
        cur.close()
        db.close()
    except Exception as e:
        log_error('database', 'Audit log DB write failed', e)


def _on_app_stop():
    try:
        log_audit('system', 'APP_STOP', 'LDAP Portal application stopped')
        log_audit_db('system', 'APP_STOP', 'LDAP Portal application stopped')
    except Exception:
        pass


atexit.register(_on_app_stop)
log_audit_db('system', 'APP_START', 'LDAP Portal application started')


def _decode_ldap_first(raw_values, default=''):
    if not raw_values:
        return default
    value = raw_values[0]
    if isinstance(value, bytes):
        return value.decode('utf-8', errors='ignore')
    return str(value)


def _normalize_ldap_status(status):
    normalized = (status or 'ACTIVE').strip().upper()
    if normalized in {'LOCKED', 'LOCK', 'INACTIVE'}:
        return 'LOCKED'
    if normalized in {'DISABLED', 'FALSE', '0'}:
        return 'DISABLED'
    return 'ACTIVE'


def _safe_unbind(conn):
    if conn:
        try:
            conn.unbind_s()
        except Exception:
            pass


def _build_ldap_connection(bind_dn=None, bind_password=None):
    conn = ldap_lib.initialize(Config.LDAP_SERVER)
    conn.protocol_version = ldap_lib.VERSION3
    conn.set_option(ldap_lib.OPT_REFERRALS, 0)
    conn.set_option(ldap_lib.OPT_NETWORK_TIMEOUT, Config.LDAP_TIMEOUT)
    if Config.LDAP_TLS_ENABLED and Config.LDAP_SERVER.startswith('ldap://'):
        conn.start_tls_s()
    if bind_dn is not None:
        conn.simple_bind_s(bind_dn, bind_password)
    return conn

# ── LOGIN ──────────────────────────────────────────────────────
@app.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    ip = request.remote_addr

    if not username or not password:
        return jsonify({'success': False, 'error': 'Username and password are required'}), 400

    admin_conn = None
    user_conn = None
    try:
        # STEP 1: Search user via service bind
        admin_conn = _build_ldap_connection(Config.LDAP_ADMIN_DN, Config.LDAP_ADMIN_PASSWORD)
        try:
            search_filter = Config.LDAP_SEARCH_FILTER.format(
                username=escape_filter_chars(username)
            )
        except Exception:
            search_filter = f"(uid={escape_filter_chars(username)})"
        result = admin_conn.search_s(
            Config.LDAP_USER_SEARCH_BASE,
            ldap_lib.SCOPE_SUBTREE,
            search_filter,
            ['cn', 'title']
        )

        if not result:
            log_auth(username, 'FAILED', 'User not found in directory', ip)
            log_audit_db(username, 'LOGIN_DENIED', 'User not found in directory')
            return jsonify({'success': False, 'error': 'User not found in directory'}), 403

        user_dn, user_attrs = result[0]
        full_name = _decode_ldap_first(user_attrs.get('cn'), username)
        ldap_status = _normalize_ldap_status(_decode_ldap_first(user_attrs.get('title'), 'ACTIVE'))

        if ldap_status == 'DISABLED':
            log_auth(username, 'DENIED', 'Account is disabled', ip)
            log_audit_db(username, 'LOGIN_DENIED', 'Account is disabled')
            return jsonify({'success': False, 'error': 'Account is disabled. Contact your administrator.'}), 403
        if ldap_status == 'LOCKED':
            log_auth(username, 'DENIED', 'Account is locked', ip)
            log_audit_db(username, 'LOGIN_DENIED', 'Account is locked')
            return jsonify({'success': False, 'error': 'Account is locked. Contact your administrator.'}), 403

        # STEP 2: User bind (real-time credential validation)
        user_conn = _build_ldap_connection(user_dn, password)

        # STEP 3: Optional DB profile enrichment (non-blocking)
        try:
            db = psycopg2.connect(
                host=Config.DB_HOST, database=Config.DB_NAME,
                user=Config.DB_USER, password=Config.DB_PASSWORD
            )
            cur = db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cur.execute("SELECT full_name FROM ldap_users WHERE username = %s", (username,))
            user = cur.fetchone()
            if user and user.get('full_name'):
                full_name = user['full_name']
            cur.close()
            db.close()
        except Exception as db_err:
            log_error('database', 'Profile lookup failed during login', db_err)

        # STEP 4: Issue token + log
        token = create_access_token(identity=username)
        log_auth(username, 'SUCCESS', 'Login successful', ip)
        log_audit_db(username, 'LOGIN', 'User logged in successfully')
        return jsonify({
            'success': True,
            'token': token,
            'username': username,
            'full_name': full_name
        })

    except ldap_lib.INVALID_CREDENTIALS:
        log_auth(username, 'FAILED', 'Invalid credentials', ip)
        log_audit_db(username, 'LOGIN_FAILED', 'Invalid credentials')
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401

    except ldap_lib.SERVER_DOWN:
        log_auth(username, 'FAILED', 'LDAP server unavailable', ip)
        log_error('ldap', 'LDAP server is down', 'SERVER_DOWN')
        log_audit_db(username, 'LOGIN_FAILED', 'LDAP server unavailable')
        return jsonify({'success': False, 'error': 'LDAP server is unavailable. Please contact your administrator.'}), 503

    except ldap_lib.TIMEOUT:
        log_auth(username, 'FAILED', 'LDAP connection timed out', ip)
        log_error('ldap', 'LDAP connection timed out', 'TIMEOUT')
        log_audit_db(username, 'LOGIN_FAILED', 'LDAP connection timed out')
        return jsonify({'success': False, 'error': 'LDAP server timed out. Please try again later.'}), 503

    except ldap_lib.CONNECT_ERROR:
        log_auth(username, 'FAILED', 'LDAP connection error', ip)
        log_error('ldap', 'LDAP connection error', 'CONNECT_ERROR')
        log_audit_db(username, 'LOGIN_FAILED', 'LDAP connection error')
        return jsonify({'success': False, 'error': 'Cannot connect to LDAP server. Please contact your administrator.'}), 503

    except Exception as e:
        log_auth(username, 'FAILED', f'Unexpected error: {str(e)}', ip)
        log_error('login', 'Unexpected login error', e)
        log_audit_db(username, 'LOGIN_FAILED', f'Unexpected error: {str(e)}')
        return jsonify({'success': False, 'error': 'An unexpected error occurred. Please try again.'}), 500
    finally:
        _safe_unbind(user_conn)
        _safe_unbind(admin_conn)

# ── LOGOUT ─────────────────────────────────────────────────────
@app.route('/auth/logout', methods=['POST'])
@jwt_required()
def logout():
    username = get_jwt_identity()
    log_auth(username, 'LOGOUT', 'User logged out')
    log_audit_db(username, 'LOGOUT', 'User logged out')
    log_audit('system', 'LOGOUT', f'{username} logged out')
    return jsonify({'success': True, 'message': 'Logged out successfully'})

# ── HEALTH ─────────────────────────────────────────────────────
@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'service': 'LDAP Portal API'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=Config.PORT, debug=Config.DEBUG)
