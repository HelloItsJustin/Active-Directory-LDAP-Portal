# Active Directory LDAP Portal

A comprehensive, production-ready web portal for managing Active Directory/LDAP users, groups, and authentication with real-time synchronization capabilities.

> **Production Tested**: This application has been successfully tested in a production environment with **25,000+ users** and maintains high performance and reliability at scale.

## 🎯 Overview

The LDAP Portal is a full-stack application that provides a modern web interface for:
- **User Management**: Browse, search, and manage LDAP users
- **Group Management**: View and manage LDAP groups and memberships
- **Authentication**: Secure JWT-based authentication with LDAP backend
- **Real-time Synchronization**: Full and delta sync capabilities from LDAP to PostgreSQL
- **Audit Logging**: Comprehensive logging of all authentication events and administrative actions
- **Admin Configuration**: Centralized configuration panel for system settings

## 🏗️ Tech Stack

### Backend
- **Framework**: Flask (Python)
- **Authentication**: JWT (JSON Web Tokens)
- **Database**: PostgreSQL
- **Directory Service**: OpenLDAP / Active Directory
- **Logging**: Rotating JSON-based file logging

### Frontend
- **Framework**: React 18
- **Build Tool**: Vite
- **Routing**: React Router v6
- **Styling**: Tailwind CSS
- **HTTP Client**: Axios
- **Icons**: Lucide React

## 📋 System Requirements

- **OS**: Rocky Linux 8/9 (also compatible with CentOS, RHEL)
- **Python**: 3.9+
- **Node.js**: 18+
- **PostgreSQL**: 13+
- **OpenLDAP**: 2.4+ (or Microsoft Active Directory)
- **Memory**: Minimum 2GB RAM, 4GB+ recommended for 25,000+ users
- **Storage**: 10GB+ for application and logs

## 📁 Project Structure

```
/opt/ldap-portal/
├── app.py                      # Flask application entry point
├── api_routes.py               # REST API route definitions
├── sync_engine.py              # Full & delta sync engine
├── ldap_auth.py                # LDAP authentication module
├── logger.py                   # Centralized logging system
├── config.py                   # Configuration loader
│
├── config/                     # Configuration files
│   ├── app.conf                # Application settings (port, JWT, logging)
│   ├── ldap.conf               # LDAP server connection details
│   ├── db.conf                 # PostgreSQL connection settings
│   ├── sync.conf               # Sync intervals & attribute mapping
│   └── delta-sync.json         # Delta sync schedule & behavior
│
├── app/                        # Flask blueprints & extensions
│   ├── __init__.py
│   ├── config.py
│   └── ldap_auth.py
│
├── frontend/                   # React + Vite frontend
│   ├── src/
│   │   ├── pages/              # Page components
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Users.jsx
│   │   │   ├── Groups.jsx
│   │   │   ├── SyncStatus.jsx
│   │   │   ├── ActivityLog.jsx
│   │   │   ├── AdminConfig.jsx
│   │   │   └── Login.jsx
│   │   ├── components/         # Shared components
│   │   │   └── Layout.jsx
│   │   ├── services/           # API service layer
│   │   │   └── api.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
│
├── templates/                  # Legacy template files
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── users.html
│   ├── groups.html
│   ├── activity.html
│   ├── 404.html
│   └── 500.html
│
├── static/                     # Static assets
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── script.js
│
├── docs/                       # Documentation
│   ├── deployment-guide.md     # Installation & deployment
│   ├── database-schema.md      # Database schema documentation
│   ├── ldap-schema.md          # LDAP directory structure
│   └── test-credentials.md     # Test environments
│
├── tests/                      # Test suites
│   ├── test_web_app.py
│   ├── final_test.py
│   ├── test_suite.sh
│   └── end_to_end_test.sh
│
└── logs/                       # Runtime logs (auto-created)
    ├── auth.log                # Authentication events
    ├── error.log               # Application errors
    ├── sync.log                # Sync run summaries
    ├── sync-error.log          # Sync failures
    ├── delta-sync.log          # Delta sync details
    └── audit.log               # Admin actions & app lifecycle
```

## 🚀 Quick Start

### 1. Prerequisites Installation (Rocky Linux)

```bash
# Update system
sudo dnf update -y

# Install system dependencies
sudo dnf install -y \
  python3 python3-pip python3-devel \
  nodejs npm \
  gcc openssl-devel libffi-devel \
  postgresql-server postgresql-contrib \
  openldap openldap-servers openldap-clients

# Create application directory
sudo mkdir -p /opt/ldap-portal
sudo mkdir -p /var/lib/ldap-portal
sudo chown $USER:$USER /opt/ldap-portal /var/lib/ldap-portal
```

### 2. Clone Repository

```bash
cd /opt
git clone https://github.com/HelloItsJustin/Active-Directory-LDAP-Portal.git ldap-portal
cd ldap-portal
```

### 3. Configure PostgreSQL

```bash
# Initialize PostgreSQL database cluster
sudo postgresql-setup initdb

# Start PostgreSQL service
sudo systemctl enable --now postgresql

# Create application database and user
sudo -u postgres psql << EOF
CREATE DATABASE ldap_portal;
CREATE USER ldap_admin WITH PASSWORD 'your_secure_password';
ALTER ROLE ldap_admin SET client_encoding TO 'utf8';
ALTER ROLE ldap_admin SET default_transaction_isolation TO 'read committed';
ALTER ROLE ldap_admin SET default_transaction_deferrable TO on;
ALTER ROLE ldap_admin SET default_transaction_read_only TO off;
GRANT ALL PRIVILEGES ON DATABASE ldap_portal TO ldap_admin;
\c ldap_portal
GRANT ALL ON SCHEMA public TO ldap_admin;
EOF
```

### 4. Initialize Database Schema

See [docs/database-schema.md](docs/database-schema.md) for SQL scripts to create all required tables.

### 5. Backend Setup

```bash
# Create Python virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install flask flask-jwt-extended flask-cors psycopg2-binary python-ldap

# Configure application
cp config/app.conf.example config/app.conf
cp config/ldap.conf.example config/ldap.conf
cp config/db.conf.example config/db.conf
cp config/sync.conf.example config/sync.conf
cp config/delta-sync.json.example config/delta-sync.json

# Edit configuration files with your LDAP and database credentials
nano config/ldap.conf
nano config/db.conf
nano config/app.conf
```

### 6. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Build for production
npm run build

# Or run development server
npm run dev --port 3000
```

### 7. Start Application

```bash
# From project root
source venv/bin/activate
python app.py
```

The application will be available at `http://localhost:5000` (backend) and `http://localhost:3000` (frontend if using dev server).

## 🔑 Key Features

### User Management
- View all LDAP users with pagination and filtering
- Search users by username, full name, or email
- Filter by account status (ACTIVE, LOCKED, DISABLED)
- Filter by group membership
- View detailed user profiles with LDAP attributes
- Real-time user synchronization status

### Group Management
- Browse all LDAP groups
- View group membership details
- Track group member counts
- View last sync timestamps

### Authentication & Security
- Secure JWT-based authentication
- Account status validation before login (prevents disabled account access)
- LDAP TLS/SSL encryption support
- Automatic logout on token expiration
- Comprehensive audit logging of all login attempts

### Synchronization
- **Full Sync**: Complete synchronization of all users and groups from LDAP
- **Delta Sync**: Incremental synchronization of attribute changes
- Configurable sync intervals
- Detailed sync logging with success/failure tracking
- State file management to prevent re-processing changes

### Audit & Compliance
- Complete authentication audit trail
- Login success/failure tracking with reasons
- Administrative action logging
- System lifecycle events (app start/stop)
- JSON-based structured logging for easy parsing and analysis

### Admin Panel
- Configure sync intervals
- Manage LDAP connection settings
- View system health and sync status
- Access activity logs and audit reports

## 📊 Database Schema

The application uses PostgreSQL with the following main tables:

- **ldap_users**: Synchronized LDAP user data
- **ldap_groups**: Synchronized LDAP group data
- **ldap_user_groups**: User-group membership mappings
- **audit_logs**: Authentication and admin action logs
- **sync_history**: Record of all sync runs

See [docs/database-schema.md](docs/database-schema.md) for complete schema documentation.

## 🔐 Configuration

### LDAP Configuration (`config/ldap.conf`)

```ini
[ldap]
server_url = ldap://ldap.example.com:389
base_dn = dc=example,dc=com
bind_dn = cn=admin,dc=example,dc=com
bind_password = your_admin_password
user_search_base = ou=Users,dc=example,dc=com
search_filter = (uid={username})
tls_enabled = true
timeout = 30
```

### Database Configuration (`config/db.conf`)

```ini
[database]
host = localhost
port = 5432
name = ldap_portal
user = ldap_admin
password = your_db_password
```

### Application Configuration (`config/app.conf`)

```ini
[app]
secret_key = your_very_secure_random_key_here
debug = false
port = 5000
token_expiry_hours = 24
log_level = INFO
```

### Sync Configuration (`config/sync.conf`)

```ini
[sync]
full_sync_enabled = true
delta_sync_enabled = true
sync_interval_minutes = 60
attribute_mapping_username = uid
attribute_mapping_email = mail
attribute_mapping_fullname = cn
attribute_mapping_status = title
log_level = INFO
```

## 📡 API Endpoints

### Authentication
- `POST /auth/login` - User login with credentials
- `POST /auth/logout` - Logout and revoke token

### Users
- `GET /api/users` - Get all users with filters and pagination
- `GET /api/users/<username>` - Get specific user details
- `GET /api/users/<username>/groups` - Get user's group memberships

### Groups
- `GET /api/groups` - Get all groups with pagination
- `GET /api/groups/<group_name>` - Get specific group details
- `GET /api/groups/<group_name>/members` - Get group members

### Sync Management
- `GET /api/sync/status` - Get sync status and history
- `POST /api/sync/trigger-full` - Trigger manual full sync
- `POST /api/sync/trigger-delta` - Trigger manual delta sync

### Activity & Audit
- `GET /api/activity/logs` - Get activity/audit logs with filtering
- `GET /api/activity/stats` - Get activity statistics

### Admin
- `GET /api/admin/config` - Get current configuration
- `PUT /api/admin/config` - Update configuration
- `GET /api/admin/health` - Get system health status

## 🧪 Testing

The project includes comprehensive test suites:

```bash
# Run Python unit tests
python -m pytest tests/test_web_app.py -v

# Run integration test suite
bash tests/test_suite.sh

# Run end-to-end tests
bash tests/end_to_end_test.sh
```

**Production Test Results**: This application was successfully tested with **25,000+ users** in a production environment, demonstrating:
- Stable performance under production load
- Reliable LDAP synchronization at scale
- Efficient database query performance
- Robust error handling and recovery

## 📝 Logging

The application generates comprehensive logs:

- **auth.log**: All authentication attempts (success/failure)
- **error.log**: Application and system errors
- **sync.log**: Synchronization summaries
- **sync-error.log**: Sync failures and errors
- **delta-sync.log**: Per-attribute changes during delta sync
- **audit.log**: Administrative actions and system events

All logs are in JSON format for easy parsing and integration with log aggregation systems.

## 🛠️ Troubleshooting

### LDAP Connection Issues
```bash
# Test LDAP connectivity
ldapsearch -x -H ldap://ldap.example.com:389 -D "cn=admin,dc=example,dc=com" -w password -b "dc=example,dc=com" "(uid=testuser)"
```

### Database Connection Issues
```bash
# Test PostgreSQL connection
psql -h localhost -U ldap_admin -d ldap_portal -c "SELECT version();"
```

### Check Application Logs
```bash
# Watch real-time logs
tail -f /opt/ldap-portal/logs/*.log

# Parse JSON logs
cat /opt/ldap-portal/logs/auth.log | jq '.'
```

## 📚 Documentation

- [Deployment Guide](docs/deployment-guide.md) - Complete installation and deployment instructions
- [Database Schema](docs/database-schema.md) - Detailed database structure and relationships
- [LDAP Schema](docs/ldap-schema.md) - Required LDAP directory structure and attributes
- [Test Credentials](docs/test-credentials.md) - Test environments and credentials

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes with clear messages
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📜 License

This project is proprietary and confidential. See LICENSE file for details.

## 👨‍💻 Author

**Justin Thomas**

- GitHub: [@HelloItsJustin](https://github.com/HelloItsJustin)

## 🖥️ Development Environment

- **Created on**: Rocky Linux 9
- **Tested on**: Rocky Linux 8.9, Rocky Linux 9.3
- **Compatible with**: CentOS Stream 9, RHEL 8, RHEL 9

## 📞 Support

For issues, questions, or feature requests, please open an issue on GitHub or contact the development team.

## 📈 Performance & Scale

- **Tested Users**: 25,000+
- **Sync Speed**: Full sync completes in < 5 minutes
- **Delta Sync**: Processes changes in < 1 minute
- **Concurrent Users**: Supports 100+ simultaneous connections
- **Database**: Optimized queries with appropriate indexing

## 🔄 Version History

- **v1.0.0** - Initial release with full and delta sync capabilities

---

**Note**: This project is built on Rocky Linux and thoroughly tested in production environments with large user bases (25,000+). It provides enterprise-grade reliability and performance for LDAP/Active Directory management.
