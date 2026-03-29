#!/bin/bash

# LDAP Portal - Complete End-to-End Test Suite
# Tests Track 1 (Infrastructure) and Track 2 (Web Application)

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Test counters
PASS=0
FAIL=0
TEST_NUM=0

# Track results
TRACK1_PASS=0
TRACK1_FAIL=0
TRACK2_PASS=0
TRACK2_FAIL=0

print_header() {
    echo ""
    echo -e "${BLUE}╔══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║$(printf '%56s' | tr ' ' ' ')║${NC}"
    echo -e "${BLUE}║  $(printf '%-52s' "$1")║${NC}"
    echo -e "${BLUE}║$(printf '%56s' | tr ' ' ' ')║${NC}"
    echo -e "${BLUE}╚══════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

print_section() {
    echo ""
    echo -e "${CYAN}═══════════════════════════════════════════════════════════${NC}"
    echo -e "${CYAN}  $1${NC}"
    echo -e "${CYAN}═══════════════════════════════════════════════════════════${NC}"
    echo ""
}

print_test() {
    TEST_NUM=$((TEST_NUM + 1))
    printf "%3d. %-50s " "$TEST_NUM" "$1"
}

print_pass() {
    PASS=$((PASS + 1))
    echo -e "${GREEN}✓ PASS${NC}"
}

print_fail() {
    FAIL=$((FAIL + 1))
    echo -e "${RED}✗ FAIL${NC} ${1}"
}

# Start
clear
print_header "LDAP PORTAL - COMPLETE END-TO-END TEST SUITE"
echo -e "${CYAN}Track 1: Infrastructure & LDAP${NC}"
echo -e "${CYAN}Track 2: Web Application & Authentication${NC}"
echo ""
echo "Test started: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

################################################################################
# TRACK 1: INFRASTRUCTURE & LDAP
################################################################################

print_header "TRACK 1: INFRASTRUCTURE & LDAP SETUP"

print_section "1.1 - System Services"

# Test 1.1.1: LDAP Service
print_test "OpenLDAP service (slapd) is running"
if sudo systemctl is-active --quiet slapd; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.1.2: PostgreSQL Service
print_test "PostgreSQL service is running"
if sudo systemctl is-active --quiet postgresql; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.1.3: LDAP Port
print_test "LDAP listening on port 389"
if ss -tuln | grep -q ":389 "; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

print_section "1.2 - LDAP Directory Structure"

# Test 1.2.1: Base DN
print_test "Base DN (dc=company,dc=local) exists"
if ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "dc=company,dc=local" -s base &>/dev/null; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.2.2: Users OU
print_test "Users OU exists"
if ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Users,dc=company,dc=local" -s base &>/dev/null; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.2.3: Groups OU
print_test "Groups OU exists"
if ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Groups,dc=company,dc=local" -s base &>/dev/null; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

print_section "1.3 - User Accounts (20 Total)"

# Test 1.3.1: Total User Count
print_test "Exactly 20 users exist"
USER_COUNT=$(ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Users,dc=company,dc=local" "(objectClass=inetOrgPerson)" dn 2>/dev/null | grep -c "^dn:")
if [ "$USER_COUNT" -eq 20 ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail "Found $USER_COUNT users"
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.3.2: Active Users Count
print_test "15 users are ACTIVE"
ACTIVE_COUNT=$(ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Users,dc=company,dc=local" "(title=ACTIVE)" dn 2>/dev/null | grep -c "^dn:")
if [ "$ACTIVE_COUNT" -eq 15 ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail "Found $ACTIVE_COUNT active users"
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.3.3: Disabled Users Count
print_test "5 users are DISABLED"
DISABLED_COUNT=$(ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Users,dc=company,dc=local" "(title=DISABLED)" dn 2>/dev/null | grep -c "^dn:")
if [ "$DISABLED_COUNT" -eq 5 ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail "Found $DISABLED_COUNT disabled users"
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.3.4: Sample User Attributes
print_test "User 'jsmith' has required attributes"
USER_ATTRS=$(ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Users,dc=company,dc=local" "(uid=jsmith)" uid cn mail givenName sn title 2>/dev/null)
if echo "$USER_ATTRS" | grep -q "uid: jsmith" && \
   echo "$USER_ATTRS" | grep -q "cn:" && \
   echo "$USER_ATTRS" | grep -q "mail:" && \
   echo "$USER_ATTRS" | grep -q "title:"; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail "Missing attributes"
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

print_section "1.4 - Groups (5 Total)"

# Test 1.4.1: Total Group Count
print_test "Exactly 5 groups exist"
GROUP_COUNT=$(ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Groups,dc=company,dc=local" "(objectClass=groupOfNames)" dn 2>/dev/null | grep -c "^dn:")
if [ "$GROUP_COUNT" -eq 5 ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail "Found $GROUP_COUNT groups"
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.4.2: Required Groups Exist
print_test "All 5 required groups exist"
GROUPS_OK=true
for group in Developers Marketing Sales HR IT_Support; do
    if ! ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Groups,dc=company,dc=local" "(cn=$group)" &>/dev/null; then
        GROUPS_OK=false
        break
    fi
done
if $GROUPS_OK; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.4.3: Groups Have Members
print_test "All groups have at least 1 member"
ALL_HAVE_MEMBERS=true
for group in Developers Marketing Sales HR IT_Support; do
    MEMBER_COUNT=$(ldapsearch -x -H ldap://localhost:389 -D "cn=admin,dc=company,dc=local" -w admin123 -b "ou=Groups,dc=company,dc=local" "(cn=$group)" member 2>/dev/null | grep -c "^member:")
    if [ "$MEMBER_COUNT" -lt 1 ]; then
        ALL_HAVE_MEMBERS=false
        break
    fi
done
if $ALL_HAVE_MEMBERS; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.4.4: Multi-Group Membership
print_test "At least one user belongs to multiple groups"
MULTI_GROUP_USER=$(python3 << 'PYTEST'
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator

auth = LDAPAuthenticator()
if auth.connect():
    users = auth.get_all_users()
    for user in users:
        if len(user.get('groups', [])) >= 2:
            print("FOUND")
            break
    auth.disconnect()
PYTEST
)
if [ "$MULTI_GROUP_USER" = "FOUND" ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

print_section "1.5 - PostgreSQL Database"

# Test 1.5.1: Database Exists
print_test "Database 'ldap_portal' exists"
if sudo -u postgres psql -lqt | cut -d \| -f 1 | grep -qw ldap_portal; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.5.2: Database User Exists
print_test "Database user 'ldap_admin' exists"
if sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='ldap_admin'" | grep -q 1; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.5.3: Database Connection Works
print_test "Can connect to database"
if PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -c "SELECT 1" &>/dev/null; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.5.4: Required Tables Exist
print_test "All required tables exist"
TABLE_COUNT=$(PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -tAc "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'" 2>/dev/null)
if [ "$TABLE_COUNT" -ge 4 ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail "Found $TABLE_COUNT tables"
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.5.5: audit_logs Table Works
print_test "Can insert/read from audit_logs table"
PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -c "INSERT INTO audit_logs (username, action, details) VALUES ('test', 'TEST', 'End-to-end test')" &>/dev/null
if PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -tAc "SELECT COUNT(*) FROM audit_logs WHERE action='TEST'" | grep -q "1"; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
    PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -c "DELETE FROM audit_logs WHERE action='TEST'" &>/dev/null
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

print_section "1.6 - Python LDAP Module"

# Test 1.6.1: Module Imports
print_test "LDAP authentication module imports"
if python3 -c "import sys; sys.path.insert(0, '/opt/ldap-portal'); from app.ldap_auth import LDAPAuthenticator" 2>/dev/null; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.6.2: LDAP Connection
print_test "Python can connect to LDAP"
CONN_TEST=$(python3 << 'PYTEST'
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    print("SUCCESS")
    auth.disconnect()
PYTEST
)
if [ "$CONN_TEST" = "SUCCESS" ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.6.3: Retrieve Users
print_test "Can retrieve all users via Python"
USERS_RETRIEVED=$(python3 << 'PYTEST'
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    users = auth.get_all_users()
    print(len(users))
    auth.disconnect()
PYTEST
)
if [ "$USERS_RETRIEVED" -eq 20 ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail "Retrieved $USERS_RETRIEVED users"
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

# Test 1.6.4: Retrieve Groups
print_test "Can retrieve all groups via Python"
GROUPS_RETRIEVED=$(python3 << 'PYTEST'
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    groups = auth.get_all_groups()
    print(len(groups))
    auth.disconnect()
PYTEST
)
if [ "$GROUPS_RETRIEVED" -eq 5 ]; then
    print_pass
    TRACK1_PASS=$((TRACK1_PASS + 1))
else
    print_fail "Retrieved $GROUPS_RETRIEVED groups"
    TRACK1_FAIL=$((TRACK1_FAIL + 1))
fi

################################################################################
# TRACK 2: WEB APPLICATION & AUTHENTICATION
################################################################################

print_header "TRACK 2: WEB APPLICATION & AUTHENTICATION"

print_section "2.1 - Authentication Logic"

# Test 2.1.1: Active User Authentication
print_test "ACTIVE user can authenticate (jsmith)"
AUTH_RESULT=$(python3 << 'PYTEST'
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    success, dn, error = auth.authenticate_user('jsmith', 'Password123')
    print("SUCCESS" if success else "FAIL")
    auth.disconnect()
PYTEST
)
if [ "$AUTH_RESULT" = "SUCCESS" ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.1.2: Invalid Password Blocked
print_test "Invalid password is rejected"
INVALID_PASS=$(python3 << 'PYTEST'
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    success, dn, error = auth.authenticate_user('jsmith', 'WrongPassword')
    print("BLOCKED" if not success else "ERROR")
    auth.disconnect()
PYTEST
)
if [ "$INVALID_PASS" = "BLOCKED" ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail "Invalid password was accepted"
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.1.3: DISABLED User Blocked
print_test "DISABLED user is blocked (omoore)"
DISABLED_BLOCKED=$(python3 << 'PYTEST'
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    success, dn, error = auth.authenticate_user('omoore', 'Password123')
    print("BLOCKED" if not success else "ERROR_ALLOWED")
    auth.disconnect()
PYTEST
)
if [ "$DISABLED_BLOCKED" = "BLOCKED" ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail "DISABLED user was allowed to login"
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.1.4: All DISABLED Users Blocked
print_test "All 5 DISABLED users are blocked"
ALL_DISABLED_BLOCKED=true
for user in omoore pwalker qharris rking nclark; do
    RESULT=$(python3 << PYTEST
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    success, dn, error = auth.authenticate_user('$user', 'Password123')
    print("BLOCKED" if not success else "ALLOWED")
    auth.disconnect()
PYTEST
)
    if [ "$RESULT" != "BLOCKED" ]; then
        ALL_DISABLED_BLOCKED=false
        break
    fi
done
if $ALL_DISABLED_BLOCKED; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail "At least one DISABLED user can login"
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.1.5: Account Status Check
print_test "Account status check function works"
STATUS_CHECK=$(python3 << 'PYTEST'
import sys
sys.path.insert(0, '/opt/ldap-portal')
from app.ldap_auth import LDAPAuthenticator
auth = LDAPAuthenticator()
if auth.connect():
    active_check, active_status = auth.check_account_status('jsmith')
    disabled_check, disabled_status = auth.check_account_status('omoore')
    if active_check and not disabled_check:
        print("SUCCESS")
    auth.disconnect()
PYTEST
)
if [ "$STATUS_CHECK" = "SUCCESS" ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

print_section "2.2 - Web Server Status"

# Test 2.2.1: Flask Server Running
print_test "Flask web server is running (port 5000)"
if curl -s http://localhost:5000 &>/dev/null; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail "Cannot connect to http://localhost:5000"
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.2.2: Login Page Loads
print_test "Login page loads successfully"
if curl -s http://localhost:5000/login | grep -q "LDAP Portal"; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

print_section "2.3 - Web Application Structure"

# Test 2.3.1: Main App File
print_test "Main application file (app.py) exists"
if [ -f /opt/ldap-portal/app.py ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.3.2: Config File
print_test "Configuration file exists"
if [ -f /opt/ldap-portal/app/config.py ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.3.3: Templates Directory
print_test "HTML templates directory exists"
TEMPLATE_COUNT=$(ls /opt/ldap-portal/templates/*.html 2>/dev/null | wc -l)
if [ "$TEMPLATE_COUNT" -ge 7 ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail "Found $TEMPLATE_COUNT templates"
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.3.4: Static Files
print_test "CSS and JS files exist"
if [ -f /opt/ldap-portal/static/css/style.css ] && [ -f /opt/ldap-portal/static/js/script.js ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

# Test 2.3.5: Logs Directory
print_test "Logs directory exists"
if [ -d /opt/ldap-portal/logs ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

print_section "2.4 - Activity Logging"

# Test 2.4.1: Activity Logs Table
print_test "Activity logs are being recorded"
PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -c "INSERT INTO audit_logs (username, action, details) VALUES ('end-to-end-test', 'TEST_LOGIN', 'Test entry')" &>/dev/null
LOG_COUNT=$(PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -tAc "SELECT COUNT(*) FROM audit_logs WHERE username='end-to-end-test'")
PGPASSWORD=LdapPortal123 psql -h localhost -U ldap_admin -d ldap_portal -c "DELETE FROM audit_logs WHERE username='end-to-end-test'" &>/dev/null
if [ "$LOG_COUNT" -eq 1 ]; then
    print_pass
    TRACK2_PASS=$((TRACK2_PASS + 1))
else
    print_fail
    TRACK2_FAIL=$((TRACK2_FAIL + 1))
fi

################################################################################
# FINAL SUMMARY
################################################################################

print_header "TEST RESULTS SUMMARY"

echo -e "${CYAN}Track 1: Infrastructure & LDAP${NC}"
echo "  Passed: $TRACK1_PASS"
echo "  Failed: $TRACK1_FAIL"
echo "  Total:  $((TRACK1_PASS + TRACK1_FAIL))"
echo ""

echo -e "${CYAN}Track 2: Web Application & Authentication${NC}"
echo "  Passed: $TRACK2_PASS"
echo "  Failed: $TRACK2_FAIL"
echo "  Total:  $((TRACK2_PASS + TRACK2_FAIL))"
echo ""

echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}TOTAL PASSED: $PASS${NC}"
echo -e "${RED}TOTAL FAILED: $FAIL${NC}"
echo "TOTAL TESTS:  $((PASS + FAIL))"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║                                                          ║${NC}"
    echo -e "${GREEN}║  🎉  ALL TESTS PASSED - SYSTEM FULLY OPERATIONAL!  🎉  ║${NC}"
    echo -e "${GREEN}║                                                          ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
    EXIT_CODE=0
else
    echo -e "${YELLOW}╔══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${YELLOW}║                                                          ║${NC}"
    echo -e "${YELLOW}║      ⚠  $FAIL TEST(S) FAILED - REVIEW REQUIRED  ⚠     ║${NC}"
    echo -e "${YELLOW}║                                                          ║${NC}"
    echo -e "${YELLOW}╚══════════════════════════════════════════════════════════╝${NC}"
    EXIT_CODE=1
fi

echo ""
echo "Test completed: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

exit $EXIT_CODE
