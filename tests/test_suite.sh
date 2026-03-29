#!/bin/bash

# LDAP Portal - Comprehensive Test Suite
# Tests all components built so far

echo "================================================"
echo "LDAP PORTAL - COMPREHENSIVE TEST SUITE"
echo "Date: $(date)"
echo "================================================"
echo ""

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PASS=0
FAIL=0

# Function to print test results
print_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓ PASS${NC} - $2"
        ((PASS++))
    else
        echo -e "${RED}✗ FAIL${NC} - $2"
        ((FAIL++))
    fi
}

echo "================================================"
echo "TEST 1: System Prerequisites"
echo "================================================"

# Test 1.1: Check if OpenLDAP is installed
which ldapsearch >/dev/null 2>&1
print_result $? "OpenLDAP client tools installed"

# Test 1.2: Check if PostgreSQL is installed
psql --version &>/dev/null
print_result $? "PostgreSQL installed"

# Test 1.3: Check if Python3 is installed
python3 --version &>/dev/null
print_result $? "Python3 installed"

# Test 1.4: Check Python LDAP module
python3 -c "import ldap" 2>/dev/null
print_result $? "Python LDAP module installed"

# Test 1.5: Check Flask installed
python3 -c "import flask" 2>/dev/null
print_result $? "Flask installed"

echo ""
echo "================================================"
echo "TEST 2: LDAP Server Status"
echo "================================================"

# Test 2.1: Check if slapd service is running
sudo systemctl is-active --quiet slapd
print_result $? "LDAP service (slapd) is running"

# Test 2.2: Check if LDAP port 389 is listening
ss -tuln | grep -q ":389 "
print_result $? "LDAP port 389 is listening"

# Test 2.3: Test LDAP connection
ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "dc=company,dc=local" -s base &>/dev/null
print_result $? "LDAP admin authentication works"

# Test 2.4: Check Base DN exists
ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "dc=company,dc=local" -s base "(objectClass=*)" &>/dev/null
print_result $? "Base DN (dc=company,dc=local) exists"

echo ""
echo "================================================"
echo "TEST 3: LDAP Directory Structure"
echo "================================================"

# Test 3.1: Check Users OU exists
ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Users,dc=company,dc=local" -s base &>/dev/null
print_result $? "Users OU exists"

# Test 3.2: Check Groups OU exists
ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Groups,dc=company,dc=local" -s base &>/dev/null
print_result $? "Groups OU exists"

# Test 3.3: Count users in LDAP
USER_COUNT=$(ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Users,dc=company,dc=local" "(objectClass=inetOrgPerson)" dn 2>/dev/null | grep -c "^dn:")
if [ "$USER_COUNT" -ge 20 ]; then
    print_result 0 "Found $USER_COUNT users (expected 20)"
else
    print_result 1 "Found $USER_COUNT users (expected 20)"
fi

# Test 3.4: Count groups in LDAP
GROUP_COUNT=$(ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Groups,dc=company,dc=local" "(objectClass=groupOfNames)" dn 2>/dev/null | grep -c "^dn:")
if [ "$GROUP_COUNT" -ge 5 ]; then
    print_result 0 "Found $GROUP_COUNT groups (expected 5)"
else
    print_result 1 "Found $GROUP_COUNT groups (expected 5)"
fi

echo ""
echo "================================================"
echo "TEST 4: PostgreSQL Database"
echo "================================================"

# Test 4.1: Check if PostgreSQL service is running
sudo systemctl is-active --quiet postgresql
print_result $? "PostgreSQL service is running"

# Test 4.2: Check if database exists
sudo -u postgres psql -lqt | cut -d \| -f 1 | grep -qw ldap_portal
print_result $? "Database 'ldap_portal' exists"

# Test 4.3: Check if ldap_admin user exists
sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='ldap_admin'" | grep -q 1
print_result $? "Database user 'ldap_admin' exists"

# Test 4.4: Test database connection
PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -c "SELECT 1" &>/dev/null
print_result $? "Database connection works"

# Test 4.5: Check if tables exist
TABLE_COUNT=$(PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -tAc "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'" 2>/dev/null)
if [ "$TABLE_COUNT" -ge 3 ]; then
    print_result 0 "Found $TABLE_COUNT tables in database"
else
    print_result 1 "Found $TABLE_COUNT tables (expected at least 3)"
fi

echo ""
echo "================================================"
echo "TEST 5: Project Structure"
echo "================================================"

# Test 5.1: Check project directory
test -d /opt/ldap-portal
print_result $? "Project directory exists"

# Test 5.2: Check app directory
test -d /opt/ldap-portal/app
print_result $? "App directory exists"

# Test 5.3: Check config file
test -f /opt/ldap-portal/app/config.py
print_result $? "Configuration file exists"

# Test 5.4: Check LDAP auth module
test -f /opt/ldap-portal/app/ldap_auth.py
print_result $? "LDAP authentication module exists"

# Test 5.5: Check logs directory
test -d /opt/ldap-portal/logs
print_result $? "Logs directory exists"

# Test 5.6: Check static directory
test -d /opt/ldap-portal/static
print_result $? "Static files directory exists"

# Test 5.7: Check templates directory
test -d /opt/ldap-portal/templates
print_result $? "Templates directory exists"

echo ""
echo "================================================"
echo "TEST 6: LDAP Authentication Module"
echo "================================================"

# Test 6.1: Test LDAP module import
python3 -c "import sys; sys.path.insert(0, '/opt/ldap-portal'); from app.ldap_auth import LDAPAuthenticator" 2>/dev/null
print_result $? "LDAP module imports successfully"

# Test 6.2: Test LDAP connection through Python
OUTPUT=$(python3 -c "
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
print('success' if auth.connect() else 'fail')
auth.disconnect()
" 2>/dev/null)
if [ "$OUTPUT" = "success" ]; then
    print_result 0 "Python LDAP connection successful"
else
    print_result 1 "Python LDAP connection failed"
fi

# Test 6.3: Test user retrieval
USER_RETRIEVED=$(python3 -c "
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    users = auth.get_all_users()
    print(len(users))
    auth.disconnect()
" 2>/dev/null)
if [ "$USER_RETRIEVED" -ge 20 ]; then
    print_result 0 "Retrieved $USER_RETRIEVED users via Python"
else
    print_result 1 "Retrieved $USER_RETRIEVED users (expected 20)"
fi

# Test 6.4: Test group retrieval
GROUP_RETRIEVED=$(python3 -c "
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    groups = auth.get_all_groups()
    print(len(groups))
    auth.disconnect()
" 2>/dev/null)
if [ "$GROUP_RETRIEVED" -ge 5 ]; then
    print_result 0 "Retrieved $GROUP_RETRIEVED groups via Python"
else
    print_result 1 "Retrieved $GROUP_RETRIEVED groups (expected 5)"
fi

echo ""
echo "================================================"
echo "TEST 7: Sample User Authentication"
echo "================================================"

# Test 7.1: Test authentication with jsmith
AUTH_TEST=$(python3 -c "
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    success, dn, error = auth.authenticate_user('jsmith', 'Password123')
    print('success' if success else 'fail')
    auth.disconnect()
" 2>/dev/null)
if [ "$AUTH_TEST" = "success" ]; then
    print_result 0 "User authentication test (jsmith) passed"
else
    print_result 1 "User authentication test (jsmith) failed"
fi

# Test 7.2: Test failed authentication with wrong password
FAIL_AUTH=$(python3 -c "
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    success, dn, error = auth.authenticate_user('jsmith', 'WrongPassword')
    print('fail' if not success else 'unexpected')
    auth.disconnect()
" 2>/dev/null)
if [ "$FAIL_AUTH" = "fail" ]; then
    print_result 0 "Failed authentication correctly rejected"
else
    print_result 1 "Failed authentication not properly handled"
fi

echo ""
echo "================================================"
echo "TEST 8: Configuration Validation"
echo "================================================"

# Test 8.1: Check if LDAP_BIND_PASSWORD is set
grep -q "LDAP_BIND_PASSWORD = \"admin123\"" /opt/ldap-portal/app/config.py
print_result $? "LDAP bind password configured"

# Test 8.2: Check database credentials
grep -q "DB_PASSWORD = \"LdapPortal123\"" /opt/ldap-portal/app/config.py
print_result $? "Database password configured"

# Test 8.3: Check LDAP server URL
grep -q "LDAP_SERVER = \"ldap://localhost:389\"" /opt/ldap-portal/app/config.py
print_result $? "LDAP server URL configured"

# Test 8.4: Check Base DN
grep -q "LDAP_BASE_DN = \"dc=company,dc=local\"" /opt/ldap-portal/app/config.py
print_result $? "Base DN configured"

echo ""
echo "================================================"
echo "TEST SUMMARY"
echo "================================================"
echo -e "${GREEN}PASSED: $PASS${NC}"
echo -e "${RED}FAILED: $FAIL${NC}"
echo "TOTAL:  $((PASS + FAIL))"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}🎉 ALL TESTS PASSED!${NC}"
    echo "Your LDAP Portal setup is ready for the web interface!"
    exit 0
else
    echo -e "${YELLOW}⚠ Some tests failed. Review the output above.${NC}"
    exit 1
fi
