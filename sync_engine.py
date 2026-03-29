import ldap
import psycopg2
import logging
import os
import json
from logging.handlers import RotatingFileHandler
from datetime import datetime, timezone, timedelta
from pathlib import Path
from config import Config

# LOGGING SETUP
LOG_DIR = '/opt/ldap-portal/logs'
os.makedirs(LOG_DIR, exist_ok=True)


class JsonLineFormatter(logging.Formatter):
    """Serialize each log record as one JSON line."""
    def format(self, record):
        payload = {
            "timestamp": datetime.now().isoformat(),
            "level": record.levelname,
            "logger": record.name,
        }
        message = record.getMessage()
        merged_json_message = False
        if isinstance(message, str):
            stripped = message.strip()
            if stripped.startswith("{") and stripped.endswith("}"):
                try:
                    parsed = json.loads(stripped)
                    if isinstance(parsed, dict):
                        payload.update(parsed)
                        merged_json_message = True
                except Exception:
                    pass
        if not merged_json_message:
            payload["message"] = message
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def _configure_rotating_logger(name, filename, level):
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False
    if logger.handlers:
        logger.handlers.clear()

    handler = RotatingFileHandler(
        os.path.join(LOG_DIR, filename),
        maxBytes=5 * 1024 * 1024,
        backupCount=5
    )
    handler.setFormatter(JsonLineFormatter())
    logger.addHandler(handler)
    return logger


def _resolve_log_level(level_name, default=logging.INFO):
    return getattr(logging, str(level_name).upper(), default)


# sync.log / sync-error.log / delta-sync.log
sync_logger = _configure_rotating_logger('sync_engine', 'sync.log', _resolve_log_level(Config.SYNC_LOG_LEVEL))
sync_error_logger = _configure_rotating_logger('sync_engine_error', 'sync-error.log', logging.ERROR)
delta_logger = _configure_rotating_logger('delta_sync_engine', 'delta-sync.log', _resolve_log_level(Config.SYNC_LOG_LEVEL))


class SyncEngine:
    def __init__(self):
        self.ldap_server = Config.LDAP_SERVER
        self.base_dn = Config.LDAP_BASE_DN
        self.admin_dn = Config.LDAP_ADMIN_DN
        self.admin_password = Config.LDAP_ADMIN_PASSWORD
        self.user_base_dn = Config.LDAP_USER_SEARCH_BASE or f"ou=Users,{self.base_dn}"
        self.group_base_dn = f"ou=Groups,{self.base_dn}"
        self.attr_username = Config.SYNC_ATTR_USERNAME
        self.attr_email = Config.SYNC_ATTR_EMAIL
        self.attr_full_name = Config.SYNC_ATTR_FULLNAME
        self.attr_status = Config.SYNC_ATTR_STATUS
        self.conn = None
        self.db_conn = None

    def _decode_first(self, raw_values, default=''):
        if not raw_values:
            return default
        value = raw_values[0]
        if isinstance(value, bytes):
            return value.decode('utf-8', errors='ignore')
        return str(value)

    def _ldap_attr(self, attrs, primary, fallback=None, default=''):
        keys = [primary]
        if fallback:
            keys.extend(fallback)
        for key in keys:
            if key and attrs.get(key):
                return self._decode_first(attrs.get(key), default=default)
        return default

    def _normalize_status(self, status):
        normalized = (status or 'ACTIVE').strip().upper()
        if normalized in {'FALSE', '0'}:
            return 'DISABLED'
        if normalized in {'LOCKED', 'LOCK', 'INACTIVE'}:
            return 'LOCKED'
        if normalized == 'DISABLED':
            return 'DISABLED'
        return 'ACTIVE'

    def _build_user_attribute_list(self, include_modify_timestamp=False):
        attrs = []
        for attr in (
            self.attr_username,
            self.attr_full_name,
            'givenName',
            'sn',
            self.attr_email,
            self.attr_status,
            'title',
            'uidNumber'
        ):
            if attr and attr not in attrs:
                attrs.append(attr)
        if include_modify_timestamp and 'modifyTimestamp' not in attrs:
            attrs.append('modifyTimestamp')
        return attrs

    # LDAP CONNECTION
    def ldap_connect(self):
        try:
            self.conn = ldap.initialize(self.ldap_server)
            self.conn.protocol_version = ldap.VERSION3
            self.conn.set_option(ldap.OPT_REFERRALS, 0)
            self.conn.set_option(ldap.OPT_NETWORK_TIMEOUT, Config.LDAP_TIMEOUT)
            if Config.LDAP_TLS_ENABLED and self.ldap_server.startswith('ldap://'):
                self.conn.start_tls_s()
            self.conn.simple_bind_s(self.admin_dn, self.admin_password)
            return True
        except ldap.LDAPError as e:
            sync_error_logger.error(f"LDAP connection failed: {e}")
            return False

    def ldap_disconnect(self):
        if self.conn:
            try:
                self.conn.unbind_s()
            except:
                pass

    # DATABASE CONNECTION
    def db_connect(self):
        try:
            self.db_conn = psycopg2.connect(
                host=Config.DB_HOST,
                database=Config.DB_NAME,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD
            )
            return True
        except Exception as e:
            sync_error_logger.error(f"Database connection failed: {e}")
            return False

    def db_disconnect(self):
        if self.db_conn:
            try:
                self.db_conn.close()
            except:
                pass

    # FULL SYNC
    def full_sync(self):
        sync_logger.info("=" * 60)
        sync_logger.info("FULL SYNC STARTED")
        sync_logger.info("=" * 60)

        started_at = datetime.now()
        users_processed = 0
        groups_processed = 0
        errors = 0

        if not self.ldap_connect():
            sync_error_logger.error("Full sync aborted - LDAP connection failed")
            self._record_sync_history('FULL', started_at, 'FAILED', 0, 0, "LDAP connection failed")
            return False

        if not self.db_connect():
            sync_error_logger.error("Full sync aborted - Database connection failed")
            self.ldap_disconnect()
            self._record_sync_history('FULL', started_at, 'FAILED', 0, 0, "DB connection failed")
            return False

        try:
            cur = self.db_conn.cursor()

            # ----------------------------------------
            # SYNC USERS
            # ----------------------------------------
            sync_logger.info("Fetching all users from LDAP...")

            user_search = self.conn.search_s(
                self.user_base_dn,
                ldap.SCOPE_SUBTREE,
                "(objectClass=inetOrgPerson)",
                self._build_user_attribute_list()
            )

            sync_logger.info(f"Found {len(user_search)} users in LDAP")

            for dn, attrs in user_search:
                try:
                    username = self._ldap_attr(attrs, self.attr_username, fallback=['uid'])
                    full_name = self._ldap_attr(attrs, self.attr_full_name, fallback=['cn'])
                    first_name = self._ldap_attr(attrs, 'givenName')
                    last_name = self._ldap_attr(attrs, 'sn')
                    email = self._ldap_attr(attrs, self.attr_email, fallback=['mail'])
                    status = self._normalize_status(
                        self._ldap_attr(attrs, self.attr_status, fallback=['title'], default='ACTIVE')
                    )
                    uid_number_raw = self._ldap_attr(attrs, 'uidNumber', default='0')
                    uid_number = int(uid_number_raw) if uid_number_raw else 0

                    if not username:
                        continue

                    cur.execute("""
                        INSERT INTO ldap_users 
                            (username, full_name, first_name, last_name, email, status, ldap_dn, ldap_uid_number, last_synced, updated_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                        ON CONFLICT (username) DO UPDATE SET
                            full_name = EXCLUDED.full_name,
                            first_name = EXCLUDED.first_name,
                            last_name = EXCLUDED.last_name,
                            email = EXCLUDED.email,
                            status = EXCLUDED.status,
                            ldap_dn = EXCLUDED.ldap_dn,
                            ldap_uid_number = EXCLUDED.ldap_uid_number,
                            last_synced = NOW(),
                            updated_at = NOW()
                    """, (username, full_name, first_name, last_name, email, status, dn, uid_number))

                    users_processed += 1
                    sync_logger.info(f"  ✓ Synced user: {username} ({status})")

                except Exception as e:
                    errors += 1
                    sync_error_logger.error(f"Error syncing user {dn}: {e}")

            # ----------------------------------------
            # SYNC GROUPS
            # ----------------------------------------
            sync_logger.info("Fetching all groups from LDAP...")

            group_search = self.conn.search_s(
                self.group_base_dn,
                ldap.SCOPE_SUBTREE,
                "(objectClass=groupOfNames)",
                ['cn', 'description', 'member']
            )

            sync_logger.info(f"Found {len(group_search)} groups in LDAP")

            cur.execute("DELETE FROM ldap_user_groups")

            for dn, attrs in group_search:
                try:
                    group_name = attrs.get('cn', [b''])[0].decode('utf-8')
                    description = attrs.get('description', [b''])[0].decode('utf-8') if attrs.get('description') else ''
                    members = attrs.get('member', [])
                    member_count = len(members)

                    if not group_name:
                        continue

                    cur.execute("""
                        INSERT INTO ldap_groups 
                            (group_name, description, ldap_dn, member_count, last_synced, updated_at)
                        VALUES (%s, %s, %s, %s, NOW(), NOW())
                        ON CONFLICT (group_name) DO UPDATE SET
                            description = EXCLUDED.description,
                            ldap_dn = EXCLUDED.ldap_dn,
                            member_count = EXCLUDED.member_count,
                            last_synced = NOW(),
                            updated_at = NOW()
                    """, (group_name, description, dn, member_count))

                    for member_dn in members:
                        try:
                            member_dn_str = member_dn.decode('utf-8') if isinstance(member_dn, bytes) else member_dn
                            username = member_dn_str.split(',')[0].replace('uid=', '')
                            cur.execute("""
                                INSERT INTO ldap_user_groups (username, group_name, ldap_user_dn, ldap_group_dn)
                                VALUES (%s, %s, %s, %s)
                                ON CONFLICT (username, group_name) DO NOTHING
                            """, (username, group_name, member_dn_str, dn))
                        except Exception as e:
                            sync_error_logger.error(f"Error syncing membership {member_dn}: {e}")

                    groups_processed += 1
                    sync_logger.info(f"  ✓ Synced group: {group_name} ({member_count} members)")

                except Exception as e:
                    errors += 1
                    sync_error_logger.error(f"Error syncing group {dn}: {e}")

            self.db_conn.commit()
            cur.close()

            completed_at = datetime.now()
            duration = (completed_at - started_at).seconds

            sync_logger.info("=" * 60)
            sync_logger.info(f"FULL SYNC COMPLETED SUCCESSFULLY")
            sync_logger.info(f"  Users processed:  {users_processed}")
            sync_logger.info(f"  Groups processed: {groups_processed}")
            sync_logger.info(f"  Errors:           {errors}")
            sync_logger.info(f"  Duration:         {duration} seconds")
            sync_logger.info("=" * 60)

            self._record_sync_history('FULL', started_at, 'SUCCESS', users_processed, groups_processed)
            self._update_sync_state('FULL', 'SUCCESS', users_processed + groups_processed, errors)

            return True

        except Exception as e:
            self.db_conn.rollback()
            sync_error_logger.error(f"Full sync failed with error: {e}")
            self._record_sync_history('FULL', started_at, 'FAILED', users_processed, groups_processed, str(e))
            return False

        finally:
            self.ldap_disconnect()
            self.db_disconnect()

    # HELPER METHODS
    def _record_sync_history(self, sync_type, started_at, status, users, groups, error=None):
        try:
            conn = psycopg2.connect(
                host=Config.DB_HOST, database=Config.DB_NAME,
                user=Config.DB_USER, password=Config.DB_PASSWORD
            )
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO sync_history 
                    (sync_type, started_at, completed_at, status, users_processed, groups_processed, error_message)
                VALUES (%s, %s, NOW(), %s, %s, %s, %s)
            """, (sync_type, started_at, status, users, groups, error))
            conn.commit()
            cur.close()
            conn.close()
        except Exception as e:
            sync_error_logger.error(f"Failed to record sync history: {e}")

    def _record_sync_history(self, sync_type, started_at, status, users, groups, error=None):
        try:
            conn = psycopg2.connect(
                host=Config.DB_HOST, database=Config.DB_NAME,
                user=Config.DB_USER, password=Config.DB_PASSWORD
            )
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO sync_history
                    (sync_type, started_at, completed_at, status, users_processed, groups_processed, error_message)
                VALUES (%s, %s, NOW(), %s, %s, %s, %s)
            """, (sync_type, started_at, status, users, groups, error))
            conn.commit()
            cur.close()
            conn.close()
        except Exception as e:
            sync_error_logger.error(f"Failed to record sync history: {e}")

    def _update_sync_state(self, sync_type, status, processed, failed):
        try:
            conn = psycopg2.connect(
                host=Config.DB_HOST, database=Config.DB_NAME,
                user=Config.DB_USER, password=Config.DB_PASSWORD
            )
            cur = conn.cursor()
            cur.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name = 'sync_state'
            """)
            columns = {row[0] for row in cur.fetchall()}

            if 'last_sync_timestamp' in columns:
                sync_time_column = 'last_sync_timestamp'
            elif 'last_sync_time' in columns:
                sync_time_column = 'last_sync_time'
            else:
                raise ValueError("sync_state table missing last sync time column")

            if 'records_failed' in columns:
                query = f"""
                    INSERT INTO sync_state (
                        sync_type, {sync_time_column}, last_successful_sync, status, records_processed, records_failed
                    )
                    VALUES (
                        %s, NOW(), CASE WHEN %s = 'SUCCESS' THEN NOW() ELSE NULL END, %s, %s, %s
                    )
                    ON CONFLICT (sync_type) DO UPDATE SET
                        {sync_time_column} = NOW(),
                        last_successful_sync = CASE
                            WHEN EXCLUDED.status = 'SUCCESS' THEN NOW()
                            ELSE sync_state.last_successful_sync
                        END,
                        status = EXCLUDED.status,
                        records_processed = EXCLUDED.records_processed,
                        records_failed = EXCLUDED.records_failed
                """
                params = (sync_type, status, status, processed, failed)
            else:
                query = f"""
                    INSERT INTO sync_state (
                        sync_type, {sync_time_column}, last_successful_sync, status, records_processed
                    )
                    VALUES (
                        %s, NOW(), CASE WHEN %s = 'SUCCESS' THEN NOW() ELSE NULL END, %s, %s
                    )
                    ON CONFLICT (sync_type) DO UPDATE SET
                        {sync_time_column} = NOW(),
                        last_successful_sync = CASE
                            WHEN EXCLUDED.status = 'SUCCESS' THEN NOW()
                            ELSE sync_state.last_successful_sync
                        END,
                        status = EXCLUDED.status,
                        records_processed = EXCLUDED.records_processed
                """
                params = (sync_type, status, status, processed)

            cur.execute(query, params)
            conn.commit()
            cur.close()
            conn.close()
        except Exception as e:
            sync_error_logger.error(f"Failed to update sync state: {e}")

# DELTA SYNC ENGINE
class DeltaSyncEngine(SyncEngine):

    def __init__(self):
        super().__init__()
        self.config = self._load_config()
        self.state_path = Path(self.config['deltaSync']['lastSyncState']['path'])
        self.state_path.parent.mkdir(parents=True, exist_ok=True)

    def _load_config(self):
        with open('/opt/ldap-portal/config/delta-sync.json') as f:
            return json.load(f)

    def _get_last_sync_time(self):
        try:
            if self.state_path.exists():
                data = json.loads(self.state_path.read_text())
                return data.get('last_sync_time')
        except Exception as e:
            sync_error_logger.error(f"Failed to read delta state: {e}")
        return None

    def _save_sync_state(self, sync_time):
        try:
            # Converting to UTC before saving
            if isinstance(sync_time, datetime):
                utc_time = sync_time - timedelta(hours=5, minutes=30)
            else:
                utc_time = sync_time
            self.state_path.write_text(json.dumps({
                'last_sync_time': utc_time.isoformat(),
                'saved_at': utc_time.isoformat()
            }))
            sync_logger.info(f"Delta state saved: {utc_time.isoformat()} UTC")
        except Exception as e:
            sync_error_logger.error(f"Failed to save delta state: {e}")

    def delta_sync(self):
        cfg = self.config['deltaSync']
        if not cfg.get('enabled', False):
            sync_logger.info("Delta sync disabled in delta-sync.json")
            return True

        sync_logger.info("=" * 60)
        sync_logger.info("DELTA SYNC STARTED")
        sync_logger.info("=" * 60)

        started_at = datetime.now()
        last_sync = self._get_last_sync_time()
        users_processed = 0
        groups_processed = 0
        errors = 0

        if not last_sync:
            sync_logger.info("No previous delta state — falling back to full sync")
            return self.full_sync()

        sync_logger.info(f"Detecting changes since: {last_sync}")

        if not self.ldap_connect():
            sync_error_logger.error("Delta sync aborted — LDAP connection failed")
            self._record_sync_history('DELTA', started_at, 'FAILED', 0, 0, "LDAP connection failed")
            return False

        if not self.db_connect():
            sync_error_logger.error("Delta sync aborted — DB connection failed")
            self.ldap_disconnect()
            self._record_sync_history('DELTA', started_at, 'FAILED', 0, 0, "DB connection failed")
            return False

        try:
            cur = self.db_conn.cursor()
            dt = datetime.fromisoformat(last_sync)
            ldap_ts = dt.strftime('%Y%m%d%H%M%SZ')
            change_attr = cfg.get('changeDetection', {}).get('ldapAttribute', 'modifyTimestamp')
            change_filter = f"({change_attr}>={ldap_ts})"

            sync_logger.info(f"LDAP change filter: {change_filter}")

            # DELTA USERS
            if cfg['scope'].get('users', True):
                try:
                    user_search = self.conn.search_s(
                        self.user_base_dn, ldap.SCOPE_SUBTREE,
                        f"(&(objectClass=inetOrgPerson){change_filter})",
                        self._build_user_attribute_list(include_modify_timestamp=True)
                    )
                    sync_logger.info(f"Found {len(user_search)} changed users")
                    for dn, attrs in user_search:
                        try:
                            username = self._ldap_attr(attrs, self.attr_username, fallback=['uid'])
                            full_name = self._ldap_attr(attrs, self.attr_full_name, fallback=['cn'])
                            first_name = self._ldap_attr(attrs, 'givenName')
                            last_name = self._ldap_attr(attrs, 'sn')
                            email = self._ldap_attr(attrs, self.attr_email, fallback=['mail'])
                            new_status = self._normalize_status(
                                self._ldap_attr(attrs, self.attr_status, fallback=['title'], default='ACTIVE')
                            )
                            uid_number_raw = self._ldap_attr(attrs, 'uidNumber', default='0')
                            uid_number = int(uid_number_raw) if uid_number_raw else 0
                            if not username:
                                continue

                            old_cur = self.db_conn.cursor()
                            old_cur.execute("SELECT status, email, full_name FROM ldap_users WHERE username=%s", (username,))
                            old_user = old_cur.fetchone()
                            old_cur.close()
                            is_new = old_user is None

                            if not is_new:
                                old_status, old_email, old_full_name = old_user
                                for attr, old_val, new_val in [
                                    ('status',    old_status,    new_status),
                                    ('email',     old_email,     email),
                                    ('full_name', old_full_name, full_name)
                                ]:
                                    if old_val != new_val:
                                        delta_logger.info(json.dumps({
                                            "timestamp":   datetime.now().isoformat(),
                                            "dn":          dn,
                                            "attribute":   attr,
                                            "old_value":   old_val,
                                            "new_value":   new_val,
                                            "change_type": "DISABLE" if (attr == "status" and new_val == "DISABLED") else "UPDATE"
                                        }))
                            else:
                                delta_logger.info(json.dumps({
                                    "timestamp":   datetime.now().isoformat(),
                                    "dn":          dn,
                                    "attribute":   "ALL",
                                    "old_value":   None,
                                    "new_value":   f"New user: {username}",
                                    "change_type": "CREATE"
                                }))

                            cur.execute("""
                                INSERT INTO ldap_users
                                    (username, full_name, first_name, last_name, email, status, ldap_dn, ldap_uid_number, last_synced, updated_at)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                                ON CONFLICT (username) DO UPDATE SET
                                    full_name  = EXCLUDED.full_name,
                                    first_name = EXCLUDED.first_name,
                                    last_name  = EXCLUDED.last_name,
                                    email      = EXCLUDED.email,
                                    status     = EXCLUDED.status,
                                    ldap_dn    = EXCLUDED.ldap_dn,
                                    last_synced = NOW(),
                                    updated_at  = NOW()
                            """, (username, full_name, first_name, last_name, email, new_status, dn, uid_number))
                            users_processed += 1
                            sync_logger.info(f"  ✓ Delta user: {username} [{'CREATE' if is_new else 'UPDATE'}]")

                        except Exception as e:
                            errors += 1
                            sync_error_logger.error(f"Delta user error {dn}: {e}")

                except Exception as e:
                    errors += 1
                    sync_error_logger.error(f"LDAP delta user search failed: {e}")

            # DELTA GROUPS
            if cfg['scope'].get('groups', True):
                try:
                    group_search = self.conn.search_s(
                        self.group_base_dn, ldap.SCOPE_SUBTREE,
                        f"(&(objectClass=groupOfNames){change_filter})",
                        ['cn', 'description', 'member', change_attr]
                    )
                    sync_logger.info(f"Found {len(group_search)} changed groups")
                    for dn, attrs in group_search:
                        try:
                            group_name  = attrs.get('cn',          [b''])[0].decode()
                            description = attrs.get('description', [b''])[0].decode() if attrs.get('description') else ''
                            members     = attrs.get('member', [])
                            if not group_name:
                                continue

                            delta_logger.info(json.dumps({
                                "timestamp":   datetime.now().isoformat(),
                                "dn":          dn,
                                "attribute":   "group_membership",
                                "old_value":   None,
                                "new_value":   f"{len(members)} members",
                                "change_type": "UPDATE"
                            }))

                            cur.execute("""
                                INSERT INTO ldap_groups (group_name, description, ldap_dn, member_count, last_synced, updated_at)
                                VALUES (%s, %s, %s, %s, NOW(), NOW())
                                ON CONFLICT (group_name) DO UPDATE SET
                                    description  = EXCLUDED.description,
                                    member_count = EXCLUDED.member_count,
                                    last_synced  = NOW(),
                                    updated_at   = NOW()
                            """, (group_name, description, dn, len(members)))

                            cur.execute("DELETE FROM ldap_user_groups WHERE group_name=%s", (group_name,))
                            for m in members:
                                try:
                                    m_str = m.decode() if isinstance(m, bytes) else m
                                    uname = m_str.split(',')[0].replace('uid=', '')
                                    cur.execute("""
                                        INSERT INTO ldap_user_groups (username, group_name, ldap_user_dn, ldap_group_dn)
                                        VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING
                                    """, (uname, group_name, m_str, dn))
                                except Exception as e:
                                    sync_error_logger.error(f"Delta membership error {m}: {e}")

                            groups_processed += 1
                            sync_logger.info(f"  ✓ Delta group: {group_name}")

                        except Exception as e:
                            errors += 1
                            sync_error_logger.error(f"Delta group error {dn}: {e}")

                except Exception as e:
                    errors += 1
                    sync_error_logger.error(f"LDAP delta group search failed: {e}")

            self.db_conn.commit()
            cur.close()
            completed_at = datetime.now()
            duration = (completed_at - started_at).seconds

            sync_logger.info("=" * 60)
            sync_logger.info(f"DELTA SYNC COMPLETED | Users: {users_processed} | Groups: {groups_processed} | Errors: {errors} | Duration: {duration}s")
            sync_logger.info("=" * 60)

            self._save_sync_state(completed_at)
            self._record_sync_history('DELTA', started_at, 'SUCCESS', users_processed, groups_processed)
            return True

        except Exception as e:
            self.db_conn.rollback()
            sync_error_logger.error(f"Delta sync failed: {e}")
            self._record_sync_history('DELTA', started_at, 'FAILED', users_processed, groups_processed, str(e))
            return False

        finally:
            self.ldap_disconnect()
            self.db_disconnect()


# AUTO SCHEDULER
def start_delta_scheduler():
    import threading
    import time

    def _loop():
        while True:
            try:
                if not Config.DELTA_SYNC_ENABLED:
                    time.sleep(60)
                    continue
                with open('/opt/ldap-portal/config/delta-sync.json') as f:
                    cfg = json.load(f)['deltaSync']
                if not cfg.get('enabled', False):
                    time.sleep(60)
                    continue
                expr = cfg.get('schedule', {}).get('expression', '')
                parts = expr.strip().split()
                minutes = Config.SYNC_INTERVAL_MINUTES
                if parts and parts[0].startswith('*/'):
                    minutes = int(parts[0][2:])
                sync_logger.info(f"Delta scheduler: next run in {minutes} minutes")
                time.sleep(minutes * 60)
                sync_logger.info("Delta scheduler: triggering automatic delta sync")
                DeltaSyncEngine().delta_sync()
            except Exception as e:
                sync_error_logger.error(f"Scheduler error: {e}")
                time.sleep(60)

    t = threading.Thread(target=_loop, daemon=True)
    t.start()
    sync_logger.info("Delta sync scheduler started")


# MAIN - Run full sync when executed directly
if __name__ == '__main__':
    engine = SyncEngine()
    print("Starting Full Sync...")
    success = engine.full_sync()
    if success:
        print("Full sync completed successfully!")
    else:
        print("Full sync failed! Check logs/sync-error.log")
