"""
Configuration file for LDAP Portal
"""

# LDAP Configuration
LDAP_SERVER = "ldap://localhost:389"
LDAP_BASE_DN = "dc=company,dc=local"
LDAP_BIND_DN = "cn=admin,dc=company,dc=local"
LDAP_BIND_PASSWORD = "admin123"

# User and Group OUs
LDAP_USER_OU = "ou=Users,dc=company,dc=local"
LDAP_GROUP_OU = "ou=Groups,dc=company,dc=local"

# Database Configuration
DB_HOST = "localhost"
DB_NAME = "ldap_portal"
DB_USER = "ldap_admin"
DB_PASSWORD = "LdapPortal123"
DB_PORT = 5432

# Flask Configuration
SECRET_KEY = "your-secret-key-change-this-in-production"
SESSION_TYPE = "filesystem"

# Logging
LOG_DIR = "/opt/ldap-portal/logs"
