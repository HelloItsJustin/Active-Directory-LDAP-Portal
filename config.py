import configparser
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(BASE_DIR, 'config')

def _load(filename):
    cfg = configparser.ConfigParser()
    cfg.read(os.path.join(CONFIG_DIR, filename))
    return cfg

_app  = _load('app.conf')
_ldap = _load('ldap.conf')
_db   = _load('db.conf')
_sync = _load('sync.conf')

class Config:
    # App
    SECRET_KEY            = _app.get('app', 'secret_key')
    DEBUG                 = _app.getboolean('app', 'debug')
    PORT                  = _app.getint('app', 'port')
    TOKEN_EXPIRY_HOURS    = _app.getint('app', 'token_expiry_hours')
    LOG_LEVEL             = _app.get('app', 'log_level')

    # LDAP
    LDAP_SERVER           = _ldap.get('ldap', 'server_url')
    LDAP_BASE_DN          = _ldap.get('ldap', 'base_dn')
    LDAP_ADMIN_DN         = _ldap.get('ldap', 'bind_dn')
    LDAP_ADMIN_PASSWORD   = _ldap.get('ldap', 'bind_password')
    LDAP_USER_SEARCH_BASE = _ldap.get('ldap', 'user_search_base')
    LDAP_SEARCH_FILTER    = _ldap.get('ldap', 'search_filter')
    LDAP_TLS_ENABLED      = _ldap.getboolean('ldap', 'tls_enabled')
    LDAP_TIMEOUT          = _ldap.getint('ldap', 'timeout')

    # Database
    DB_HOST               = _db.get('database', 'host')
    DB_PORT               = _db.getint('database', 'port')
    DB_NAME               = _db.get('database', 'name')
    DB_USER               = _db.get('database', 'user')
    DB_PASSWORD           = _db.get('database', 'password')

    # Sync
    FULL_SYNC_ENABLED     = _sync.getboolean('sync', 'full_sync_enabled')
    DELTA_SYNC_ENABLED    = _sync.getboolean('sync', 'delta_sync_enabled')
    SYNC_INTERVAL_MINUTES = _sync.getint('sync', 'sync_interval_minutes')
    SYNC_ATTR_USERNAME    = _sync.get('sync', 'attribute_mapping_username', fallback='uid')
    SYNC_ATTR_EMAIL       = _sync.get('sync', 'attribute_mapping_email', fallback='mail')
    SYNC_ATTR_FULLNAME    = _sync.get('sync', 'attribute_mapping_fullname', fallback='cn')
    SYNC_ATTR_STATUS      = _sync.get('sync', 'attribute_mapping_status', fallback='title')
    SYNC_LOG_LEVEL        = _sync.get('sync', 'log_level')
