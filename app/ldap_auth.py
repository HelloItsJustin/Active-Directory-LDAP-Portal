"""
LDAP Authentication Module
Handles LDAP connections, user authentication, and user/group retrieval
"""

import ldap
import logging
from app.config import (
    LDAP_SERVER, LDAP_BASE_DN, LDAP_BIND_DN, LDAP_BIND_PASSWORD,
    LDAP_USER_OU, LDAP_GROUP_OU, LOG_DIR
)

# Setup logging
logging.basicConfig(
    filename=f"{LOG_DIR}/auth.log",
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class LDAPAuthenticator:
    """LDAP Authentication and Query Handler"""
    
    def __init__(self):
        self.server = LDAP_SERVER
        self.base_dn = LDAP_BASE_DN
        self.bind_dn = LDAP_BIND_DN
        self.bind_password = LDAP_BIND_PASSWORD
        self.connection = None
    
    def connect(self):
        """Establish connection to LDAP server"""
        try:
            self.connection = ldap.initialize(self.server)
            self.connection.set_option(ldap.OPT_REFERRALS, 0)
            self.connection.simple_bind_s(self.bind_dn, self.bind_password)
            logging.info(f"Connected to LDAP server: {self.server}")
            return True
        except ldap.LDAPError as e:
            logging.error(f"LDAP connection failed: {e}")
            return False
    
    def disconnect(self):
        """Close LDAP connection"""
        if self.connection:
            try:
                self.connection.unbind_s()
                logging.info("Disconnected from LDAP server")
            except Exception as e:
                logging.error(f"Error disconnecting: {e}")
    
    def check_account_status(self, username):
        """
        Check if user account is ACTIVE or DISABLED
        Returns: (is_active: bool, status: str)
        """
        try:
            search_filter = f"(uid={username})"
            result = self.connection.search_s(
                LDAP_USER_OU,
                ldap.SCOPE_SUBTREE,
                search_filter,
                ['title']
            )
            
            if not result:
                return False, "User not found"
            
            dn, attrs = result[0]
            description = attrs.get('title', [b'ACTIVE'])[0].decode('utf-8')
            
            if description.upper() == 'DISABLED':
                logging.warning(f"Login attempt for DISABLED account: {username}")
                return False, "DISABLED"
            
            return True, "ACTIVE"
            
        except ldap.LDAPError as e:
            logging.error(f"Error checking account status: {e}")
            return False, "Error"
    
    def authenticate_user(self, username, password):
        """
        Authenticate user against LDAP
        Returns: (success: bool, user_dn: str, error: str)
        """
        try:
            # Search for user
            search_filter = f"(uid={username})"
            result = self.connection.search_s(
                LDAP_USER_OU,
                ldap.SCOPE_SUBTREE,
                search_filter,
                ['dn', 'title']
            )
            
            if not result:
                logging.warning(f"User not found: {username}")
                return False, None, "User not found"
            
            user_dn = result[0][0]
            
            # CHECK ACCOUNT STATUS FIRST (CRITICAL!)
            is_active, status = self.check_account_status(username)
            if not is_active:
                logging.warning(f"Blocked login attempt for {status} account: {username}")
                return False, None, f"Account is {status}. Please contact administrator."
            
            # Only check password if account is ACTIVE
            try:
                temp_conn = ldap.initialize(self.server)
                temp_conn.set_option(ldap.OPT_REFERRALS, 0)
                temp_conn.simple_bind_s(user_dn, password)
                temp_conn.unbind_s()
                
                logging.info(f"User authenticated successfully: {username}")
                return True, user_dn, None
                
            except ldap.INVALID_CREDENTIALS:
                logging.warning(f"Invalid credentials for user: {username}")
                return False, None, "Invalid password"
            
        except ldap.LDAPError as e:
            logging.error(f"LDAP authentication error: {e}")
            return False, None, str(e)
    
    def get_user_groups(self, username):
        """
        Get groups that a user belongs to by searching Groups OU
        Returns: list of group DNs
        """
        try:
            user_dn = f"uid={username},{LDAP_USER_OU}"
            search_filter = f"(member={user_dn})"
            
            result = self.connection.search_s(
                LDAP_GROUP_OU,
                ldap.SCOPE_SUBTREE,
                search_filter,
                ['cn', 'dn']
            )
            
            groups = []
            for dn, attrs in result:
                if dn:
                    groups.append(dn)
            
            return groups
            
        except ldap.LDAPError as e:
            logging.error(f"Error retrieving groups for user {username}: {e}")
            return []
    
    def get_user_info(self, username):
        """
        Retrieve user information from LDAP
        Returns: dict with user attributes
        """
        try:
            search_filter = f"(uid={username})"
            attributes = ['uid', 'cn', 'mail', 'givenName', 'sn', 'title']
            
            result = self.connection.search_s(
                LDAP_USER_OU,
                ldap.SCOPE_SUBTREE,
                search_filter,
                attributes
            )
            
            if not result:
                return None
            
            dn, attrs = result[0]
            
            # Get groups for this user
            user_groups = self.get_user_groups(username)
            
            # Get account status
            account_status = attrs.get('title', [b'ACTIVE'])[0].decode('utf-8')
            
            user_info = {
                'dn': dn,
                'uid': attrs.get('uid', [b''])[0].decode('utf-8'),
                'display_name': attrs.get('cn', [b''])[0].decode('utf-8'),
                'email': attrs.get('mail', [b''])[0].decode('utf-8'),
                'given_name': attrs.get('givenName', [b''])[0].decode('utf-8'),
                'surname': attrs.get('sn', [b''])[0].decode('utf-8'),
                'account_status': account_status,
                'groups': user_groups
            }
            
            logging.info(f"Retrieved info for user: {username}")
            return user_info
            
        except ldap.LDAPError as e:
            logging.error(f"Error retrieving user info: {e}")
            return None
    
    def get_all_users(self):
        """
        Retrieve all users from LDAP
        Returns: list of user dictionaries
        """
        try:
            search_filter = "(objectClass=inetOrgPerson)"
            attributes = ['uid', 'cn', 'mail', 'givenName', 'sn', 'title']
            
            results = self.connection.search_s(
                LDAP_USER_OU,
                ldap.SCOPE_SUBTREE,
                search_filter,
                attributes
            )
            
            users = []
            for dn, attrs in results:
                if dn:
                    username = attrs.get('uid', [b''])[0].decode('utf-8')
                    
                    # Get groups for each user
                    user_groups = self.get_user_groups(username)
                    
                    # Get account status
                    account_status = attrs.get('title', [b'ACTIVE'])[0].decode('utf-8')
                    
                    user = {
                        'dn': dn,
                        'uid': username,
                        'display_name': attrs.get('cn', [b''])[0].decode('utf-8'),
                        'email': attrs.get('mail', [b''])[0].decode('utf-8'),
                        'given_name': attrs.get('givenName', [b''])[0].decode('utf-8'),
                        'surname': attrs.get('sn', [b''])[0].decode('utf-8'),
                        'account_status': account_status,
                        'groups': user_groups
                    }
                    users.append(user)
            
            logging.info(f"Retrieved {len(users)} users from LDAP")
            return users
            
        except ldap.LDAPError as e:
            logging.error(f"Error retrieving users: {e}")
            return []
    
    def get_all_groups(self):
        """
        Retrieve all groups from LDAP
        Returns: list of group dictionaries
        """
        try:
            search_filter = "(objectClass=groupOfNames)"
            attributes = ['cn', 'member']
            
            results = self.connection.search_s(
                LDAP_GROUP_OU,
                ldap.SCOPE_SUBTREE,
                search_filter,
                attributes
            )
            
            groups = []
            for dn, attrs in results:
                if dn:
                    group = {
                        'dn': dn,
                        'name': attrs.get('cn', [b''])[0].decode('utf-8'),
                        'members': [m.decode('utf-8') for m in attrs.get('member', [])]
                    }
                    groups.append(group)
            
            logging.info(f"Retrieved {len(groups)} groups from LDAP")
            return groups
            
        except ldap.LDAPError as e:
            logging.error(f"Error retrieving groups: {e}")
            return []

# Test function
def test_ldap_connection():
    """Test LDAP connection and authentication"""
    auth = LDAPAuthenticator()
    
    if auth.connect():
        print("✓ LDAP Connection successful")
        
        # Test active user
        print("\nTesting ACTIVE user (jsmith):")
        success, dn, error = auth.authenticate_user('jsmith', 'Password123')
        if success:
            print("  ✓ Login successful")
        else:
            print(f"  ✗ Login failed: {error}")
        
        # Test disabled user
        print("\nTesting DISABLED user (omoore):")
        success, dn, error = auth.authenticate_user('omoore', 'Password123')
        if success:
            print("  ✗ SECURITY ERROR: Disabled user logged in!")
        else:
            print(f"  ✓ Login correctly blocked: {error}")
        
        auth.disconnect()
        return True
    else:
        print("✗ LDAP Connection failed")
        return False

if __name__ == "__main__":
    test_ldap_connection()
