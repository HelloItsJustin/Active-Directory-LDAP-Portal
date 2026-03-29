#!/usr/bin/env python3
"""
LDAP Portal - Automated Web Application Test Suite
Tests all functionality of the web portal
"""

import requests
import time
from datetime import datetime
import sys

# Configuration
BASE_URL = "http://localhost:5000"
TEST_USERS = [
    {"username": "jsmith", "password": "Password123"},
    {"username": "ajohnson", "password": "Password123"},
    {"username": "bwilliams", "password": "Password123"},
    {"username": "cmartinez", "password": "Password123"},
]

# Colors for output
GREEN = '\033[0;32m'
RED = '\033[0;31m'
YELLOW = '\033[1;33m'
BLUE = '\033[0;34m'
NC = '\033[0m'  # No Color

# Test counters
tests_passed = 0
tests_failed = 0
test_number = 0

def print_header(text):
    print(f"\n{'='*60}")
    print(f"{BLUE}{text}{NC}")
    print(f"{'='*60}\n")

def print_test(test_name):
    global test_number
    test_number += 1
    print(f"{test_number}. {test_name}...", end=" ")

def print_pass(message=""):
    global tests_passed
    tests_passed += 1
    if message:
        print(f"{GREEN}✓ PASS{NC} - {message}")
    else:
        print(f"{GREEN}✓ PASS{NC}")

def print_fail(message=""):
    global tests_failed
    tests_failed += 1
    if message:
        print(f"{RED}✗ FAIL{NC} - {message}")
    else:
        print(f"{RED}✗ FAIL{NC}")

def print_summary():
    print(f"\n{'='*60}")
    print(f"{BLUE}TEST SUMMARY{NC}")
    print(f"{'='*60}")
    print(f"{GREEN}PASSED: {tests_passed}{NC}")
    print(f"{RED}FAILED: {tests_failed}{NC}")
    print(f"TOTAL:  {tests_passed + tests_failed}")
    print(f"{'='*60}\n")
    
    if tests_failed == 0:
        print(f"{GREEN}🎉 ALL TESTS PASSED!{NC}")
        return 0
    else:
        print(f"{YELLOW}⚠ {tests_failed} test(s) failed{NC}")
        return 1

class WebTestSession:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'LDAP-Portal-Test-Suite/1.0'
        })
    
    def test_server_running(self):
        """Test if Flask server is running"""
        print_test("Server is running")
        try:
            response = self.session.get(BASE_URL, timeout=5)
            if response.status_code in [200, 302]:
                print_pass()
                return True
            else:
                print_fail(f"Status code: {response.status_code}")
                return False
        except Exception as e:
            print_fail(f"Cannot connect to server: {e}")
            return False
    
    def test_login_page_loads(self):
        """Test if login page loads"""
        print_test("Login page loads")
        try:
            response = self.session.get(f"{BASE_URL}/login")
            if response.status_code == 200 and "LDAP Portal" in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_valid_login(self, username, password):
        """Test valid user login"""
        print_test(f"Login with valid credentials ({username})")
        try:
            response = self.session.post(
                f"{BASE_URL}/login",
                data={"username": username, "password": password},
                allow_redirects=False
            )
            
            if response.status_code == 302 and '/dashboard' in response.headers.get('Location', ''):
                print_pass()
                return True
            else:
                print_fail(f"Status: {response.status_code}")
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_invalid_login(self):
        """Test login with invalid credentials"""
        print_test("Login with invalid credentials")
        try:
            response = self.session.post(
                f"{BASE_URL}/login",
                data={"username": "invalid", "password": "wrongpassword"},
                allow_redirects=True
            )
            
            if "Login failed" in response.text or "Invalid" in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_dashboard_access(self):
        """Test dashboard access after login"""
        print_test("Dashboard access")
        try:
            response = self.session.get(f"{BASE_URL}/dashboard")
            if response.status_code == 200 and "Dashboard" in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_dashboard_data(self):
        """Test if dashboard shows correct data"""
        print_test("Dashboard displays user/group counts")
        try:
            response = self.session.get(f"{BASE_URL}/dashboard")
            text = response.text
            
            has_users = "Total Users" in text
            has_groups = "Total Groups" in text
            has_recent = "Recent" in text
            
            if has_users and has_groups and has_recent:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_users_page(self):
        """Test users list page"""
        print_test("Users page loads")
        try:
            response = self.session.get(f"{BASE_URL}/users")
            if response.status_code == 200 and "User Management" in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_user_detail_page(self, username):
        """Test individual user detail page"""
        print_test(f"User detail page ({username})")
        try:
            response = self.session.get(f"{BASE_URL}/user/{username}")
            if response.status_code == 200 and username in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_groups_page(self):
        """Test groups page"""
        print_test("Groups page loads")
        try:
            response = self.session.get(f"{BASE_URL}/groups")
            if response.status_code == 200 and "Group Management" in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_profile_page(self):
        """Test user profile page"""
        print_test("Profile page loads")
        try:
            response = self.session.get(f"{BASE_URL}/profile")
            if response.status_code == 200 and "My Profile" in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_activity_page(self):
        """Test activity log page"""
        print_test("Activity page loads")
        try:
            response = self.session.get(f"{BASE_URL}/activity")
            if response.status_code == 200 and "Activity Log" in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_api_users(self):
        """Test users API endpoint"""
        print_test("Users API endpoint")
        try:
            response = self.session.get(f"{BASE_URL}/api/users")
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and 'users' in data:
                    print_pass()
                    return True
            print_fail()
            return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_api_groups(self):
        """Test groups API endpoint"""
        print_test("Groups API endpoint")
        try:
            response = self.session.get(f"{BASE_URL}/api/groups")
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and 'groups' in data:
                    print_pass()
                    return True
            print_fail()
            return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_logout(self):
        """Test logout functionality"""
        print_test("Logout functionality")
        try:
            response = self.session.get(f"{BASE_URL}/logout", allow_redirects=False)
            if response.status_code == 302:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_unauthorized_access(self):
        """Test that logged out users can't access protected pages"""
        print_test("Unauthorized access protection")
        try:
            # Create new session (logged out)
            new_session = requests.Session()
            response = new_session.get(f"{BASE_URL}/dashboard", allow_redirects=False)
            
            if response.status_code == 302 and '/login' in response.headers.get('Location', ''):
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False
    
    def test_404_page(self):
        """Test 404 error page"""
        print_test("404 error page")
        try:
            response = self.session.get(f"{BASE_URL}/nonexistent-page")
            if response.status_code == 404 and "404" in response.text:
                print_pass()
                return True
            else:
                print_fail()
                return False
        except Exception as e:
            print_fail(f"Error: {e}")
            return False

def main():
    print(f"\n{BLUE}╔{'═'*58}╗")
    print(f"║{' '*58}║")
    print(f"║  LDAP PORTAL - AUTOMATED WEB APPLICATION TEST SUITE  ║")
    print(f"║{' '*58}║")
    print(f"╚{'═'*58}╝{NC}\n")
    
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Target URL: {BASE_URL}\n")
    
    tester = WebTestSession()
    
    # Test 1: Server Status
    print_header("TEST SUITE 1: SERVER STATUS")
    if not tester.test_server_running():
        print(f"\n{RED}ERROR: Server is not running. Please start Flask app first!{NC}")
        print(f"Run: python3 /opt/ldap-portal/app.py\n")
        return 1
    
    # Test 2: Authentication
    print_header("TEST SUITE 2: AUTHENTICATION")
    tester.test_login_page_loads()
    tester.test_invalid_login()
    
    # Login with first test user
    if tester.test_valid_login(TEST_USERS[0]["username"], TEST_USERS[0]["password"]):
        # Test 3: Dashboard
        print_header("TEST SUITE 3: DASHBOARD")
        tester.test_dashboard_access()
        tester.test_dashboard_data()
        
        # Test 4: User Management
        print_header("TEST SUITE 4: USER MANAGEMENT")
        tester.test_users_page()
        tester.test_user_detail_page("jsmith")
        tester.test_user_detail_page("ajohnson")
        
        # Test 5: Group Management
        print_header("TEST SUITE 5: GROUP MANAGEMENT")
        tester.test_groups_page()
        
        # Test 6: Profile
        print_header("TEST SUITE 6: USER PROFILE")
        tester.test_profile_page()
        
        # Test 7: Activity Logs
        print_header("TEST SUITE 7: ACTIVITY LOGS")
        tester.test_activity_page()
        
        # Test 8: API Endpoints
        print_header("TEST SUITE 8: API ENDPOINTS")
        tester.test_api_users()
        tester.test_api_groups()
        
        # Test 9: Session Management
        print_header("TEST SUITE 9: SESSION MANAGEMENT")
        tester.test_logout()
        tester.test_unauthorized_access()
        
        # Test 10: Multiple User Logins
        print_header("TEST SUITE 10: MULTIPLE USER SESSIONS")
        for user in TEST_USERS[1:3]:
            new_tester = WebTestSession()
            new_tester.test_valid_login(user["username"], user["password"])
            time.sleep(0.5)
        
        # Test 11: Error Pages
        print_header("TEST SUITE 11: ERROR HANDLING")
        tester.test_404_page()
    
    # Print final summary
    print_summary()
    
    print(f"\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    return 0 if tests_failed == 0 else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}Test suite interrupted by user{NC}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n{RED}Fatal error: {e}{NC}\n")
        sys.exit(1)
