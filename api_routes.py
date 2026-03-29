from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
import psycopg2
import psycopg2.extras
import json
from config import Config
from datetime import datetime
from logger import log_audit, log_error
_sync_running = False

api = Blueprint('api', __name__)

# DB HELPER
def get_db():
    return psycopg2.connect(
        host=Config.DB_HOST,
        database=Config.DB_NAME,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD
    )


def _load_delta_config():
    try:
        with open('/opt/ldap-portal/config/delta-sync.json') as f:
            return json.load(f).get('deltaSync', {})
    except Exception:
        return {}


def _log_audit_db(username, action, details):
    conn = None
    cur = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO audit_logs (username, action, details, timestamp)
            VALUES (%s, %s, %s, %s)
        """, (username, action, details, datetime.now()))
        conn.commit()
    except Exception as e:
        log_error('database', 'Audit log DB write failed', e)
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

# ROUTE: GET ALL USERS (with filters)
@api.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    status_filter = request.args.get('status', None)   # ?status=ACTIVE
    search = request.args.get('search', None)          # ?search=john
    group_filter = request.args.get('group', None)     # ?group=Developers
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    offset = (page - 1) * per_page

    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        query = """
            SELECT DISTINCT u.username, u.full_name, u.first_name, u.last_name,
                   u.email, u.status, u.ldap_dn, u.last_synced
            FROM ldap_users u
        """
        params = []
        conditions = []

        # Join groups if filtering by group
        if group_filter:
            query += " LEFT JOIN ldap_user_groups ug ON u.username = ug.username"
            conditions.append("ug.group_name = %s")
            params.append(group_filter)

        # Status filter
        if status_filter:
            conditions.append("u.status = %s")
            params.append(status_filter.upper())

        # Search filter
        if search:
            conditions.append("(u.username ILIKE %s OR u.full_name ILIKE %s OR u.email ILIKE %s)")
            params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        # Count total
        count_query = f"SELECT COUNT(*) FROM ({query}) AS sub"
        cur.execute(count_query, params)
        total = cur.fetchone()['count']

        # Paginate
        query += " ORDER BY u.username LIMIT %s OFFSET %s"
        params.extend([per_page, offset])
        cur.execute(query, params)
        users = cur.fetchall()

        # Get groups for each user
        result = []
        for user in users:
            cur.execute("""
                SELECT group_name FROM ldap_user_groups 
                WHERE username = %s ORDER BY group_name
            """, (user['username'],))
            user_groups = [row['group_name'] for row in cur.fetchall()]
            user_dict = dict(user)
            user_dict['groups'] = user_groups
            user_dict['last_synced'] = str(user_dict['last_synced'])
            result.append(user_dict)

        cur.close()
        conn.close()

        return jsonify({
            'success': True,
            'users': result,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ROUTE: GET SINGLE USER
@api.route('/users/<username>', methods=['GET'])
@jwt_required()
def get_user(username):
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("SELECT * FROM ldap_users WHERE username = %s", (username,))
        user = cur.fetchone()

        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        # Get groups
        cur.execute("""
            SELECT group_name FROM ldap_user_groups 
            WHERE username = %s ORDER BY group_name
        """, (username,))
        groups = [row['group_name'] for row in cur.fetchall()]

        user_dict = dict(user)
        user_dict['groups'] = groups
        user_dict['last_synced'] = str(user_dict['last_synced'])
        user_dict['created_at'] = str(user_dict['created_at'])
        user_dict['updated_at'] = str(user_dict['updated_at'])

        cur.close()
        conn.close()

        return jsonify({'success': True, 'user': user_dict})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ROUTE: GET ALL GROUPS
@api.route('/groups', methods=['GET'])
@jwt_required()
def get_groups():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("""
            SELECT group_name, description, member_count, last_synced
            FROM ldap_groups
            ORDER BY group_name
        """)
        groups = cur.fetchall()

        result = []
        for group in groups:
            # Get members for each group
            cur.execute("""
                SELECT ug.username, u.full_name, u.status
                FROM ldap_user_groups ug
                LEFT JOIN ldap_users u ON ug.username = u.username
                WHERE ug.group_name = %s
                ORDER BY ug.username
            """, (group['group_name'],))
            members = [dict(m) for m in cur.fetchall()]

            group_dict = dict(group)
            group_dict['members'] = members
            group_dict['last_synced'] = str(group_dict['last_synced'])
            result.append(group_dict)

        cur.close()
        conn.close()

        return jsonify({'success': True, 'groups': result, 'total': len(result)})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ROUTE: TRIGGER MANUAL SYNC
@api.route('/sync/trigger', methods=['POST'])
@jwt_required()
def trigger_sync():
    global _sync_running
    current_user = get_jwt_identity()
    if _sync_running:
        return jsonify({'success': False, 'error': 'Sync already in progress'}), 429
    _sync_running = True
    try:
        # Accept empty or non-JSON POST bodies (Flask 2.3+/3.x raises 415 otherwise)
        data = request.get_json(silent=True) or {}
        sync_type = data.get('type', 'full').lower()
        sync_label = sync_type.upper()
        trigger_details = f"Manual {sync_label} sync triggered from portal"
        log_audit(current_user, 'SYNC_TRIGGER', trigger_details)
        _log_audit_db(current_user, 'SYNC_TRIGGER', trigger_details)
        if sync_type == 'delta':
            if not Config.DELTA_SYNC_ENABLED:
                blocked_details = "Manual DELTA sync blocked - disabled in sync.conf"
                log_audit(current_user, 'SYNC_BLOCKED', blocked_details)
                _log_audit_db(current_user, 'SYNC_BLOCKED', blocked_details)
                return jsonify({'success': False, 'error': 'Delta sync is disabled in sync.conf'}), 400
            from sync_engine import DeltaSyncEngine
            engine = DeltaSyncEngine()
            success = engine.delta_sync()
            msg = 'Delta sync completed successfully'
        else:
            if not Config.FULL_SYNC_ENABLED:
                blocked_details = "Manual FULL sync blocked - disabled in sync.conf"
                log_audit(current_user, 'SYNC_BLOCKED', blocked_details)
                _log_audit_db(current_user, 'SYNC_BLOCKED', blocked_details)
                return jsonify({'success': False, 'error': 'Full sync is disabled in sync.conf'}), 400
            from sync_engine import SyncEngine
            engine = SyncEngine()
            success = engine.full_sync()
            msg = 'Full sync completed successfully'
        if success:
            success_details = f"Manual {sync_label} sync completed successfully"
            log_audit(current_user, 'SYNC_SUCCESS', success_details)
            _log_audit_db(current_user, 'SYNC_SUCCESS', success_details)
            return jsonify({
                'success': True,
                'message': msg,
                'sync_type': sync_type,
                'triggered_by': current_user,
                'timestamp': str(datetime.now())
            })
        else:
            failed_details = f"Manual {sync_label} sync failed - check sync-error.log"
            log_audit(current_user, 'SYNC_FAILED', failed_details)
            _log_audit_db(current_user, 'SYNC_FAILED', failed_details)
            return jsonify({'success': False, 'error': 'Sync failed, check logs'}), 500
    except Exception as e:
        exception_details = f"Manual sync error: {str(e)}"
        log_audit(current_user, 'SYNC_FAILED', exception_details)
        _log_audit_db(current_user, 'SYNC_FAILED', exception_details)
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        _sync_running = False


# ROUTE: GET SYNC STATUS
@api.route('/sync/status', methods=['GET'])
@jwt_required()
def sync_status():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Last 5 syncs
        cur.execute("""
            SELECT sync_type, started_at, completed_at, status,
                   users_processed, groups_processed, error_message
            FROM sync_history
            ORDER BY started_at DESC LIMIT 5
        """)
        history = [dict(row) for row in cur.fetchall()]
        for h in history:
            h['started_at'] = str(h['started_at'])
            h['completed_at'] = str(h['completed_at'])

        # DB stats
        cur.execute("SELECT COUNT(*) as total FROM ldap_users")
        total_users = cur.fetchone()['total']
        cur.execute("SELECT COUNT(*) as total FROM ldap_users WHERE status='ACTIVE'")
        active_users = cur.fetchone()['total']
        cur.execute("SELECT COUNT(*) as total FROM ldap_groups")
        total_groups = cur.fetchone()['total']

        cur.close()
        conn.close()

        return jsonify({
            'success': True,
            'stats': {
                'total_users': total_users,
                'active_users': active_users,
                'disabled_users': total_users - active_users,
                'total_groups': total_groups
            },
            'recent_syncs': history
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ROUTE: ADMIN CONFIG (safe/read-only view)
@api.route('/admin/config', methods=['GET'])
@jwt_required()
def admin_config():
    try:
        delta_cfg = _load_delta_config()
        return jsonify({
            'success': True,
            'config': {
                'application': {
                    'debug': Config.DEBUG,
                    'port': Config.PORT,
                    'token_expiry_hours': Config.TOKEN_EXPIRY_HOURS,
                    'log_level': Config.LOG_LEVEL,
                },
                'ldap': {
                    'server_url': Config.LDAP_SERVER,
                    'base_dn': Config.LDAP_BASE_DN,
                    'user_search_base': Config.LDAP_USER_SEARCH_BASE,
                    'search_filter': Config.LDAP_SEARCH_FILTER,
                    'tls_enabled': Config.LDAP_TLS_ENABLED,
                    'timeout_seconds': Config.LDAP_TIMEOUT,
                },
                'database': {
                    'host': Config.DB_HOST,
                    'port': Config.DB_PORT,
                    'name': Config.DB_NAME,
                    'user': Config.DB_USER,
                },
                'sync': {
                    'full_sync_enabled': Config.FULL_SYNC_ENABLED,
                    'delta_sync_enabled': Config.DELTA_SYNC_ENABLED,
                    'sync_interval_minutes': Config.SYNC_INTERVAL_MINUTES,
                    'attribute_mapping_username': Config.SYNC_ATTR_USERNAME,
                    'attribute_mapping_email': Config.SYNC_ATTR_EMAIL,
                    'attribute_mapping_fullname': Config.SYNC_ATTR_FULLNAME,
                    'attribute_mapping_status': Config.SYNC_ATTR_STATUS,
                    'log_level': Config.SYNC_LOG_LEVEL,
                },
                'delta_sync': {
                    'enabled': delta_cfg.get('enabled'),
                    'schedule_expression': delta_cfg.get('schedule', {}).get('expression'),
                    'change_attribute': delta_cfg.get('changeDetection', {}).get('ldapAttribute'),
                    'state_file': delta_cfg.get('lastSyncState', {}).get('path'),
                }
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ROUTE: DASHBOARD STATS
@api.route('/dashboard/stats', methods=['GET'])
@jwt_required()
def dashboard_stats():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("SELECT COUNT(*) as c FROM ldap_users")
        total_users = cur.fetchone()['c']

        cur.execute("SELECT COUNT(*) as c FROM ldap_users WHERE status='ACTIVE'")
        active_users = cur.fetchone()['c']

        cur.execute("SELECT COUNT(*) as c FROM ldap_users WHERE status='DISABLED'")
        disabled_users = cur.fetchone()['c']

        cur.execute("SELECT COUNT(*) as c FROM ldap_groups")
        total_groups = cur.fetchone()['c']

        cur.execute("SELECT COUNT(*) as c FROM ldap_user_groups")
        total_memberships = cur.fetchone()['c']

        cur.execute("""
            SELECT group_name, member_count 
            FROM ldap_groups 
            ORDER BY member_count DESC
        """)
        groups_breakdown = [dict(r) for r in cur.fetchall()]

        cur.execute("""
            SELECT started_at, status 
            FROM sync_history 
            ORDER BY started_at DESC LIMIT 1
        """)
        last_sync = cur.fetchone()

        cur.close()
        conn.close()

        return jsonify({
            'success': True,
            'stats': {
                'total_users': total_users,
                'active_users': active_users,
                'disabled_users': disabled_users,
                'total_groups': total_groups,
                'total_memberships': total_memberships,
                'groups_breakdown': groups_breakdown,
                'last_sync': {
                    'time': str(last_sync['started_at']) if last_sync else None,
                    'status': last_sync['status'] if last_sync else None
                }
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ROUTE: GET ACTIVITY LOG
@api.route('/activity', methods=['GET'])
@jwt_required()
def get_activity():
    limit = int(request.args.get('limit', 20))
    offset = int(request.args.get('offset', 0))
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("""
            SELECT username, action, details, timestamp
            FROM audit_logs
            ORDER BY timestamp DESC
            LIMIT %s OFFSET %s
        """, (limit, offset))
        logs = [dict(r) for r in cur.fetchall()]
        for l in logs:
            l['timestamp'] = str(l['timestamp'])

        cur.execute("SELECT COUNT(*) as total FROM audit_logs")
        total = cur.fetchone()['total']

        cur.close()
        conn.close()
        return jsonify({'success': True, 'logs': logs, 'total': total})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ROUTE: GET RECENTLY LOGGED IN USERS
@api.route('/activity/recent-logins', methods=['GET'])
@jwt_required()
def recent_logins():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            "SELECT a.username, a.timestamp, u.full_name, u.email "
            "FROM audit_logs a "
            "LEFT JOIN ldap_users u ON a.username = u.username "
            "WHERE a.action = 'LOGIN' "
            "AND a.timestamp = ("
            "    SELECT MAX(a2.timestamp) FROM audit_logs a2 "
            "    WHERE a2.username = a.username AND a2.action = 'LOGIN'"
            ") "
            "ORDER BY a.timestamp DESC "
            "LIMIT 6"
        )
        logins = [dict(r) for r in cur.fetchall()]
        for l in logins:
            l['timestamp'] = str(l['timestamp'])
        cur.close()
        conn.close()
        return jsonify({'success': True, 'logins': logins})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
