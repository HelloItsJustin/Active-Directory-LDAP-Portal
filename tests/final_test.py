#!/usr/bin/env python3
"""
LDAP Portal - Full System Test Suite
Tests: Auth, Users, Groups, Full Sync, Delta Sync, Delta Log
"""

import requests
import json
import subprocess
import time
import os
from datetime import datetime, timedelta

BASE_URL = "http://localhost:5000"
ADMIN_USER = "jdoe"
ADMIN_PASS = "Password123"
DELTA_LOG = "/opt/ldap-portal/logs/delta-sync.log"
SYNC_LOG = "/opt/ldap-portal/logs/sync.log"
ERROR_LOG = "/opt/ldap-portal/logs/sync-error.log"
STATE_FILE = "/var/lib/ldap-portal/last-delta-sync.state"
LDAP_BIND_DN = "cn=admin,dc=company,dc=local"
LDAP_BIND_PW = "admin123"
LDAP_BASE = "dc=company,dc=local"

PASS = "✅ PASS"
FAIL = "❌ FAIL"
INFO = "ℹ️  INFO"

results = []
TOKEN = None


def log(status, test_name, detail=""):
    line = f"{status} | {test_name}"
    if detail:
        line += f"\n         → {detail}"
    print(line)
    results.append((status, test_name))


def section(title):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


# ============================================================
# 1. HEALTH CHECK
# ============================================================
section("1. HEALTH CHECK")

try:
    r = requests.get(f"{BASE_URL}/health", timeout=5)
    if r.status_code == 200:
        log(PASS, "Flask server is running", f"Status: {r.status_code}")
    else:
        log(FAIL, "Flask server health check", f"Status: {r.status_code}")
except Exception as e:
    log(FAIL, "Flask server is running", f"{e}")


# ============================================================
# 2. AUTHENTICATION
# ============================================================
section("2. AUTHENTICATION")

# Valid login
try:
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": ADMIN_USER, "password": ADMIN_PASS}, timeout=5)
    data = r.json()
    if r.status_code == 200 and data.get("token"):
        TOKEN = data["token"]
        log(PASS, "Valid login returns JWT token", f"User: {ADMIN_USER}")
    else:
        log(FAIL, "Valid login returns JWT token", f"Response: {data}")
except Exception as e:
    log(FAIL, "Valid login returns JWT token", str(e))

# Invalid login
try:
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": "fakeuser", "password": "wrongpass"}, timeout=5)
    if r.status_code in (401, 403):
        log(PASS, "Invalid login is rejected", f"Status: {r.status_code}")
    else:
        log(FAIL, "Invalid login is rejected", f"Status: {r.status_code}")
except Exception as e:
    log(FAIL, "Invalid login is rejected", str(e))

# No token access
try:
    r = requests.get(f"{BASE_URL}/api/users", timeout=5)
    if r.status_code in (401, 403):
        log(PASS, "Protected route rejects missing token", f"Status: {r.status_code}")
    else:
        log(FAIL, "Protected route rejects missing token", f"Status: {r.status_code}")
except Exception as e:
    log(FAIL, "Protected route rejects missing token", str(e))


# ============================================================
# 3. USERS API
# ============================================================
section("3. USERS API")

headers = {"Authorization": f"Bearer {TOKEN}"}

try:
    r = requests.get(f"{BASE_URL}/api/users", headers=headers, timeout=5)
    data = r.json()
    users = data.get("users", data if isinstance(data, list) else [])
    if r.status_code == 200 and len(users) > 0:
        log(PASS, "GET /api/users returns user list", f"Total users: {len(users)}")
    else:
        log(FAIL, "GET /api/users returns user list", f"Response: {data}")
except Exception as e:
    log(FAIL, "GET /api/users returns user list", str(e))

# Single user
try:
    r = requests.get(f"{BASE_URL}/api/users/jsmith", headers=headers, timeout=5)
    data = r.json()
    user = data.get("user", data)
    if r.status_code == 200 and user.get("username") == "jsmith":
        log(PASS, "GET /api/users/jsmith returns correct user", f"Email: {user.get('email')}")
    else:
        log(FAIL, "GET /api/users/jsmith returns correct user", f"Response: {data}")
except Exception as e:
    log(FAIL, "GET /api/users/jsmith", str(e))

# Non-existent user
try:
    r = requests.get(f"{BASE_URL}/api/users/nonexistent_xyz", headers=headers, timeout=5)
    if r.status_code == 404:
        log(PASS, "GET /api/users/nonexistent returns 404")
    else:
        log(FAIL, "GET /api/users/nonexistent returns 404", f"Status: {r.status_code}")
except Exception as e:
    log(FAIL, "GET /api/users/nonexistent returns 404", str(e))


# ============================================================
# 4. GROUPS API
# ============================================================
section("4. GROUPS API")

try:
    r = requests.get(f"{BASE_URL}/api/groups", headers=headers, timeout=5)
    data = r.json()
    groups = data.get("groups", data if isinstance(data, list) else [])
    if r.status_code == 200 and len(groups) > 0:
        log(PASS, "GET /api/groups returns group list", f"Total groups: {len(groups)}")
    else:
        log(FAIL, "GET /api/groups returns group list", f"Response: {data}")
except Exception as e:
    log(FAIL, "GET /api/groups returns group list", str(e))


# ============================================================
# 5. FULL SYNC
# ============================================================
section("5. FULL SYNC")

try:
    r = requests.post(f"{BASE_URL}/api/sync/trigger",
                      headers=headers,
                      json={"type": "full"}, timeout=60)
    data = r.json()
    if r.status_code == 200 and data.get("success"):
        log(PASS, "Full sync triggers and completes", f"Message: {data.get('message')}")
    else:
        log(FAIL, "Full sync triggers and completes", f"Response: {data}")
except Exception as e:
    log(FAIL, "Full sync triggers and completes", str(e))

# Verify sync.log written
try:
    if os.path.exists(SYNC_LOG) and os.path.getsize(SYNC_LOG) > 0:
        log(PASS, "sync.log is written after full sync")
    else:
        log(FAIL, "sync.log is written after full sync", "File empty or missing")
except Exception as e:
    log(FAIL, "sync.log check", str(e))

# Verify error log
try:
    if os.path.exists(ERROR_LOG) and os.path.getsize(ERROR_LOG) == 0:
        log(PASS, "sync-error.log is empty (no errors)")
    else:
        size = os.path.getsize(ERROR_LOG) if os.path.exists(ERROR_LOG) else 0
        log(INFO, "sync-error.log has entries", f"Size: {size} bytes — check manually")
except Exception as e:
    log(FAIL, "sync-error.log check", str(e))


# ============================================================
# 6. DELTA SYNC - NO CHANGES
# ============================================================
section("6. DELTA SYNC — NO CHANGES")

utc_now = datetime.utcnow()
state_data = json.dumps({
    "last_sync_time": utc_now.isoformat(),
    "saved_at": utc_now.isoformat()
})
with open(STATE_FILE, 'w') as f:
    f.write(state_data)

try:
    r = requests.post(f"{BASE_URL}/api/sync/trigger",
                      headers=headers,
                      json={"type": "delta"}, timeout=30)
    data = r.json()
    if r.status_code == 200 and data.get("success"):
        log(PASS, "Delta sync with no changes completes cleanly")
    else:
        log(FAIL, "Delta sync with no changes", f"Response: {data}")
except Exception as e:
    log(FAIL, "Delta sync with no changes", str(e))


# ============================================================
# 7. DELTA SYNC - WITH REAL CHANGE
# ============================================================
section("7. DELTA SYNC — WITH REAL LDAP CHANGE")

# Seed state to 10 minutes ago in UTC
past_utc = (datetime.utcnow() - timedelta(minutes=10)).isoformat()
with open(STATE_FILE, 'w') as f:
    f.write(json.dumps({"last_sync_time": past_utc, "saved_at": past_utc}))

# Make a fresh LDAP change
test_email = f"jsmith.test{int(time.time())}@company.local"
ldap_cmd = f"""ldapmodify -x -D "{LDAP_BIND_DN}" -w {LDAP_BIND_PW} << 'EOF'
dn: uid=jsmith,ou=Users,{LDAP_BASE}
changetype: modify
replace: mail
mail: {test_email}
EOF"""

try:
    result = subprocess.run(ldap_cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        log(PASS, "LDAP change applied for delta test", f"New email: {test_email}")
    else:
        log(FAIL, "LDAP change applied for delta test", result.stderr.strip())
except Exception as e:
    log(FAIL, "LDAP change via ldapmodify", str(e))

# Record delta log size before
log_size_before = os.path.getsize(DELTA_LOG) if os.path.exists(DELTA_LOG) else 0

# Trigger delta sync
try:
    r = requests.post(f"{BASE_URL}/api/sync/trigger",
                      headers=headers,
                      json={"type": "delta"}, timeout=30)
    data = r.json()
    if r.status_code == 200 and data.get("success"):
        log(PASS, "Delta sync with change completes successfully")
    else:
        log(FAIL, "Delta sync with change", f"Response: {data}")
except Exception as e:
    log(FAIL, "Delta sync with change", str(e))

# Verify delta log grew
time.sleep(1)
log_size_after = os.path.getsize(DELTA_LOG) if os.path.exists(DELTA_LOG) else 0
if log_size_after > log_size_before:
    log(PASS, "delta-sync.log has new entry written", f"Size: {log_size_before} → {log_size_after} bytes")
else:
    log(FAIL, "delta-sync.log has new entry written", "Log size did not grow")

# Verify log entry content
try:
    with open(DELTA_LOG, 'r') as f:
        lines = f.readlines()
    last_entry = json.loads(lines[-1].split(' [INFO] ')[-1])
    assert last_entry.get("attribute") == "email"
    assert last_entry.get("new_value") == test_email
    assert last_entry.get("change_type") == "UPDATE"
    log(PASS, "delta-sync.log entry has correct content",
        f"old→new: {last_entry['old_value']} → {last_entry['new_value']}")
except Exception as e:
    log(FAIL, "delta-sync.log entry content validation", str(e))

# Verify DB was updated
try:
    import psycopg2
    conn = psycopg2.connect(host="localhost", database="ldap_portal",
                            user="ldap_admin", password="LdapPortal123")
    cur = conn.cursor()
    cur.execute("SELECT email FROM ldap_users WHERE username='jsmith'")
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row and row[0] == test_email:
        log(PASS, "PostgreSQL updated with new email from delta sync", f"Email: {row[0]}")
    else:
        log(FAIL, "PostgreSQL updated with new email", f"DB has: {row[0] if row else 'NULL'}")
except Exception as e:
    log(FAIL, "PostgreSQL email verification", str(e))


# ============================================================
# 8. STATE FILE
# ============================================================
section("8. STATE FILE")

try:
    with open(STATE_FILE, 'r') as f:
        state = json.load(f)
    last_time = state.get("last_sync_time", "")
    dt = datetime.fromisoformat(last_time)
    ist_now = datetime.utcnow() + timedelta(hours=5, minutes=30)
    diff_minutes = abs((ist_now - (dt + timedelta(hours=5, minutes=30))).seconds) // 60
    if diff_minutes < 5:
        log(PASS, "State file saved in UTC and is recent", f"Last sync UTC: {last_time}")
    else:
        log(FAIL, "State file timestamp check", f"Diff too large: {diff_minutes} mins — may not be UTC")
except Exception as e:
    log(FAIL, "State file read and validate", str(e))


# ============================================================
# 9. SYNC STATUS API
# ============================================================
section("9. SYNC STATUS API")

try:
    r = requests.get(f"{BASE_URL}/api/sync/status", headers=headers, timeout=5)
    data = r.json()
    if r.status_code == 200 and data.get("success"):
        log(PASS, "GET /api/sync/status returns sync status", f"Response: {data}")
    else:
        log(FAIL, "GET /api/sync/status", f"Response: {data}")
except Exception as e:
    log(FAIL, "GET /api/sync/status", str(e))


# ============================================================
# FINAL REPORT
# ============================================================
section("FINAL TEST REPORT")

passed = sum(1 for s, _ in results if s == PASS)
failed = sum(1 for s, _ in results if s == FAIL)
total  = len([r for r in results if r[0] != INFO])

print(f"\n  Total:  {total}")
print(f"  Passed: {passed} ✅")
print(f"  Failed: {failed} ❌")
print(f"\n  Score:  {passed}/{total} ({int(passed/total*100) if total else 0}%)")

if failed == 0:
    print("\n  🎉 ALL TESTS PASSED — System is fully operational!")
else:
    print(f"\n  ⚠️  {failed} test(s) failed — check output above for details")

print()
