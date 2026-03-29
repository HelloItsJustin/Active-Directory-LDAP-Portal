import logging
import json
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime
from config import Config

LOG_DIR = '/opt/ldap-portal/logs'
os.makedirs(LOG_DIR, exist_ok=True)

def _make_handler(filename, max_bytes=5*1024*1024, backup_count=5):
    handler = RotatingFileHandler(
        os.path.join(LOG_DIR, filename),
        maxBytes=max_bytes,
        backupCount=backup_count
    )
    handler.setFormatter(logging.Formatter('%(message)s'))
    return handler


def _resolve_log_level(level_name, default=logging.INFO):
    return getattr(logging, str(level_name).upper(), default)


def _make_logger(name, filename):
    logger = logging.getLogger(name)
    logger.setLevel(_resolve_log_level(Config.LOG_LEVEL))
    logger.propagate = False
    if logger.handlers:
        logger.handlers.clear()
    logger.addHandler(_make_handler(filename))
    return logger

_error_logger      = _make_logger('error',      'error.log')
_auth_logger       = _make_logger('auth',        'auth.log')
_sync_logger       = _make_logger('sync',        'sync.log')
_sync_err_logger   = _make_logger('sync_error',  'sync-error.log')
_delta_logger      = _make_logger('delta',       'delta-sync.log')
_audit_logger      = _make_logger('audit',       'audit.log')

def _entry(**kwargs):
    return json.dumps({"timestamp": datetime.now().isoformat(), **kwargs})

# ── Public API ────────────────────────────────────────────────

def log_error(component, message, error=None):
    _error_logger.error(_entry(level="ERROR", component=component, message=message, error=str(error) if error else None))

def log_auth(username, result, reason=None, ip=None):
    _auth_logger.info(_entry(level="INFO", username=username, result=result, reason=reason, ip=ip))

def log_sync_start(sync_type, triggered_by="scheduler"):
    _sync_logger.info(_entry(level="INFO", event="SYNC_START", sync_type=sync_type, triggered_by=triggered_by))

def log_sync_complete(sync_type, users_processed, groups_processed, duration_seconds, status="SUCCESS"):
    _sync_logger.info(_entry(level="INFO", event="SYNC_COMPLETE", sync_type=sync_type,
        users_processed=users_processed, groups_processed=groups_processed,
        duration_seconds=duration_seconds, status=status))

def log_sync_error(component, message, error=None):
    _sync_err_logger.error(_entry(level="ERROR", component=component, message=message, error=str(error) if error else None))

def log_delta(dn, attribute, old_value, new_value, change_type):
    _delta_logger.info(_entry(level="INFO", dn=dn, attribute=attribute,
        old_value=old_value, new_value=new_value, change_type=change_type))

def log_audit(username, action, details):
    _audit_logger.info(_entry(level="INFO", username=username, action=action, details=details))
