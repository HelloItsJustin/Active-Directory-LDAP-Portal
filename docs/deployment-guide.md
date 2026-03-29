# Deployment & Configuration Guide

## System Requirements
- OS: Rocky Linux 8/9
- Python: 3.9+
- Node.js: 18+
- PostgreSQL: 13+
- OpenLDAP: 2.4+

## Project Structure
/opt/ldap-portal/
├── app.py                   Flask application entry point
├── api_routes.py            REST API route definitions
├── sync_engine.py           Full sync + Delta sync engine
├── logger.py                Centralized logging module
├── config.py                Config loader (reads from config/ at runtime)
├── config/
│   ├── app.conf             App settings (port, debug, JWT expiry, log level)
│   ├── ldap.conf            LDAP server connection settings
│   ├── db.conf              PostgreSQL connection settings
│   ├── sync.conf            Sync intervals and LDAP-to-DB attribute mapping
│   └── delta-sync.json      Delta sync schedule, scope, and behavior (JSON)
├── frontend/                React + Vite frontend application
│   └── src/
├── logs/                    All runtime log files (auto-created)
│   ├── auth.log             Authentication events
│   ├── error.log            Application and LDAP errors
│   ├── sync.log             Sync run summaries
│   ├── sync-error.log       Sync failure details
│   ├── delta-sync.log       Per-attribute delta change records
│   └── audit.log            Admin actions and app lifecycle events
└── docs/                    This documentation

/var/lib/ldap-portal/
└── last-delta-sync.state    Delta sync state file (stores last successful sync timestamp)

## Installation Steps

1. Install System Dependencies
   sudo dnf install -y openldap openldap-servers openldap-clients
   sudo dnf install -y postgresql postgresql-server python3 python3-pip nodejs
   sudo mkdir -p /var/lib/ldap-portal && sudo chown $(whoami) /var/lib/ldap-portal

2. Configure OpenLDAP
   sudo systemctl enable --now slapd
   Base DN: dc=company,dc=local
   Admin DN: cn=admin,dc=company,dc=local
   OUs created: ou=Users, ou=Groups, ou=ServiceAccounts

3. Set Up PostgreSQL
   sudo postgresql-setup --initdb
   sudo systemctl enable --now postgresql
   sudo -u postgres psql -c "CREATE USER ldap_admin WITH PASSWORD 'LdapPortal123';"
   sudo -u postgres psql -c "CREATE DATABASE ldap_portal OWNER ldap_admin;"

4. Install Python Dependencies
   cd /opt/ldap-portal
   python3 -m venv venv
   source venv/bin/activate
   pip install flask flask-jwt-extended flask-cors psycopg2-binary python-ldap

5. Install Frontend Dependencies
   cd /opt/ldap-portal/frontend
   npm install

6. Configure Application (edit files in /opt/ldap-portal/config/)
   All config files are external to application code.
   No recompilation or code changes needed to update settings.
   Secrets (passwords, keys) are in config files, separate from app logic.

7. Run the Application
   Backend:  cd /opt/ldap-portal && python app.py
   Frontend: cd /opt/ldap-portal/frontend && npm run dev
   Access:   http://localhost:3000

## Configuration Reference

### app.conf
| Key | Description | Default |
|---|---|---|
| secret_key | JWT signing secret - CHANGE IN PRODUCTION | your-secret-key |
| debug | Flask debug mode | true |
| port | Backend listening port | 5000 |
| token_expiry_hours | JWT session token lifetime | 8 |
| log_level | Logging verbosity (DEBUG/INFO/WARNING/ERROR) | INFO |

### ldap.conf
| Key | Description | Example |
|---|---|---|
| server_url | LDAP server URL | ldap://localhost:389 |
| base_dn | Directory base DN | dc=company,dc=local |
| bind_dn | Service account DN for app bind | cn=admin,dc=company,dc=local |
| bind_password | Service account password | admin123 |
| user_search_base | Base DN for user searches | ou=Users,dc=company,dc=local |
| search_filter | User search filter template | (uid={username}) |
| tls_enabled | Enable TLS/LDAPS | false |
| timeout | Connection timeout in seconds | 10 |

### db.conf
| Key | Description | Example |
|---|---|---|
| host | PostgreSQL host | localhost |
| port | PostgreSQL port | 5432 |
| name | Database name | ldap_portal |
| user | Database user | ldap_admin |
| password | Database password | LdapPortal123 |

### sync.conf
| Key | Description | Example |
|---|---|---|
| full_sync_enabled | Enable full sync | true |
| delta_sync_enabled | Enable delta sync | true |
| sync_interval_minutes | Interval between syncs | 15 |
| attribute_mapping_username | LDAP attr for username | uid |
| attribute_mapping_email | LDAP attr for email | mail |
| attribute_mapping_fullname | LDAP attr for full name | cn |
| attribute_mapping_status | LDAP attr for status | title |
| log_level | Sync log verbosity | INFO |

### delta-sync.json
| Key | Description | Default |
|---|---|---|
| deltaSync.enabled | Enable/disable delta sync | true |
| deltaSync.schedule.expression | Cron schedule (no hardcoded timings) | */15 * * * * |
| deltaSync.lastSyncState.path | Path to state file | /var/lib/ldap-portal/last-delta-sync.state |
| deltaSync.changeDetection.ldapAttribute | Attribute for change detection | modifyTimestamp |
| deltaSync.scope.users | Sync user changes | true |
| deltaSync.scope.groups | Sync group changes | true |
| deltaSync.actions.create | Create new users | true |
| deltaSync.actions.update | Update changed attributes | true |
| deltaSync.actions.disable | Sync disable status | true |
| deltaSync.actions.delete | Delete removed users | false |
| deltaSync.logging.includeOldAndNewValues | Log before/after values | true |

## Authorization Rules
Portal access is controlled by the following rules (configurable in config files):
1. User must successfully authenticate against LDAP in real time
2. User LDAP account status must be ACTIVE (not DISABLED)
3. Local database passwords are NEVER used for authentication
4. JWT token issued on success, expires after token_expiry_hours (app.conf)
5. Optional: LDAP group membership can be used for role-based access (extendable)

## Log Files Reference
| File | Contents | Rotation |
|---|---|---|
| auth.log | Login success/fail/denied with username, result, IP, timestamp | 5MB max, 5 backups |
| error.log | App exceptions, LDAP failures, DB failures | 5MB max, 5 backups |
| sync.log | Sync start/complete, users/groups processed, duration | 5MB max, 5 backups |
| sync-error.log | LDAP read failures, attribute mapping errors, DB write failures | 5MB max, 5 backups |
| delta-sync.log | Per-attribute changes: DN, attribute, old value, new value, timestamp | 5MB max, 5 backups |
| audit.log | App start/stop, logouts, manual sync triggers, admin actions | 5MB max, 5 backups |

All logs are JSON-structured, human-readable, and machine-parsable.
Log level is configurable via app.conf (log_level key) without recompilation.

## Ownership & Handover
- Full source code delivered in /opt/ldap-portal/
- Full administrative access to OpenLDAP (admin DN and password in ldap.conf)
- Full administrative access to PostgreSQL (credentials in db.conf)
- No proprietary or licensed dependencies used without approval
- All configuration files documented above for full handover

## Acceptance Criteria Verification
| Criterion | How to Verify |
|---|---|
| Users can log in using LDAP credentials | Login with jdoe / Password123 - dashboard loads |
| Disabled LDAP users are not allowed to log in | Login with nclark / Password123 - access denied |
| Credential validation always occurs against LDAP | Stop slapd, attempt login - returns 503 error |
| LDAP data successfully synchronized into DB | Trigger sync, check Users and Groups pages |
| Authentication fails if LDAP service is unavailable | sudo systemctl stop slapd then attempt login |
