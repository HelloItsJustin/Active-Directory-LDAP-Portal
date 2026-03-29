# Database Schema Documentation

## Overview
- **Database**: PostgreSQL
- **Database Name**: ldap_portal
- **Owner**: ldap_admin
- **Purpose**: Stores LDAP-synchronized metadata. No LDAP passwords are stored.
- **LDAP DN Mapping**: Each user record stores the full ldap_dn and ldap_uid_number
  providing a permanent mapping between the LDAP directory entry and the application
  user record, as required for full traceability.

## Tables

### ldap_users
Stores LDAP user metadata synchronized from OpenLDAP. No passwords stored.

| Column | Type | Nullable | Default | Description |
|---|---|---|---|---|
| id | integer | NOT NULL | auto-increment | Application user ID (primary key) |
| username | varchar(100) | NOT NULL | - | LDAP uid attribute (unique) |
| full_name | varchar(200) | YES | - | LDAP cn attribute |
| first_name | varchar(100) | YES | - | LDAP givenName attribute |
| last_name | varchar(100) | YES | - | LDAP sn attribute |
| email | varchar(200) | YES | - | LDAP mail attribute |
| status | varchar(20) | YES | ACTIVE | Mirrors LDAP account status: ACTIVE or DISABLED |
| ldap_dn | text | NOT NULL | - | Full LDAP Distinguished Name (DN) - maps LDAP entry to app user |
| ldap_uid_number | integer | YES | - | LDAP uidNumber attribute |
| last_synced | timestamp | YES | NOW() | Timestamp of last successful sync |
| created_at | timestamp | YES | NOW() | Record creation time |
| updated_at | timestamp | YES | NOW() | Last update time |
Indexes: PRIMARY KEY (id), UNIQUE (username)

### ldap_groups
Stores LDAP group metadata synchronized from OpenLDAP.

| Column | Type | Nullable | Default | Description |
|---|---|---|---|---|
| id | integer | NOT NULL | auto-increment | Primary key |
| group_name | varchar(100) | NOT NULL | - | LDAP cn attribute (unique) |
| description | text | YES | - | LDAP description attribute |
| ldap_dn | text | NOT NULL | - | Full LDAP Distinguished Name (DN) |
| member_count | integer | YES | 0 | Number of members |
| last_synced | timestamp | YES | NOW() | Timestamp of last successful sync |
| created_at | timestamp | YES | NOW() | Record creation time |
| updated_at | timestamp | YES | NOW() | Last update time |
Indexes: PRIMARY KEY (id), UNIQUE (group_name)

### ldap_user_groups
Junction table mapping users to groups (many-to-many relationship).

| Column | Type | Description |
|---|---|---|
| username | varchar | References ldap_users.username |
| group_name | varchar | References ldap_groups.group_name |
| ldap_user_dn | text | Full user DN from LDAP |
| ldap_group_dn | text | Full group DN from LDAP |
Indexes: UNIQUE (username, group_name)

### audit_logs
Records all authentication events and administrative actions.

| Column | Type | Nullable | Default | Description |
|---|---|---|---|---|
| id | integer | NOT NULL | auto-increment | Primary key |
| username | varchar(255) | NOT NULL | - | Acting username |
| action | varchar(100) | NOT NULL | - | LOGIN, LOGOUT, LOGIN_FAILED, LOGIN_DENIED, APP_START etc. |
| details | text | YES | - | Human-readable detail |
| timestamp | timestamp | YES | NOW() | Event timestamp |
Indexes: PRIMARY KEY (id), INDEX (timestamp DESC), INDEX (username)

### sync_history
Records every sync run for observability and traceability.

| Column | Type | Nullable | Default | Description |
|---|---|---|---|---|
| id | integer | NOT NULL | auto-increment | Primary key |
| sync_type | varchar(50) | NOT NULL | - | FULL or DELTA |
| started_at | timestamp | YES | NOW() | Sync start time |
| completed_at | timestamp | YES | - | Sync completion time |
| status | varchar(20) | YES | - | SUCCESS or FAILED |
| users_processed | integer | YES | 0 | Number of users synced |
| groups_processed | integer | YES | 0 | Number of groups synced |
| changes_detected | integer | YES | 0 | Number of delta changes detected |
| error_message | text | YES | - | Error detail if sync failed |
Indexes: PRIMARY KEY (id)

### sync_state
Tracks the last successful sync state per sync type.

| Column | Type | Description |
|---|---|---|
| sync_type | varchar | FULL or DELTA |
| last_sync_time | timestamp | Timestamp of last sync attempt |
| last_successful_sync | timestamp | Timestamp of last confirmed success |
| status | varchar | Current sync status |
| records_processed | integer | Total records processed in last run |
| records_failed | integer | Failed records in last run |

## Security Notes
- No LDAP passwords are stored in any table (enforced by design)
- All login authentication is performed live against LDAP in real time
- ldap_dn column provides permanent mapping between LDAP DN and application user ID
- Local database passwords are never used for authentication
