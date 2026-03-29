import ldap
from config import Config

class LDAPAuthenticator:
    def __init__(self):
        self.ldap_server = Config.LDAP_SERVER
        self.base_dn = Config.LDAP_BASE_DN
        self.admin_dn = Config.LDAP_ADMIN_DN
        self.admin_password = Config.LDAP_ADMIN_PASSWORD
        self.conn = None
    
    def connect(self):
        try:
            self.conn = ldap.initialize(self.ldap_server)
            self.conn.protocol_version = ldap.VERSION3
            self.conn.set_option(ldap.OPT_REFERRALS, 0)
            self.conn.set_option(ldap.OPT_NETWORK_TIMEOUT, Config.LDAP_TIMEOUT)
            if Config.LDAP_TLS_ENABLED and self.ldap_server.startswith('ldap://'):
                self.conn.start_tls_s()
            self.conn.simple_bind_s(self.admin_dn, self.admin_password)
            return True
        except ldap.LDAPError as e:
            print(f"LDAP connection error: {e}")
            return False
    
    def disconnect(self):
        if self.conn:
            try:
                self.conn.unbind_s()
            except:
                pass
    
    def authenticate_user(self, username, password):
        """
        This function MUST check if account is DISABLED before allowing login
        """
        try:
            # Step 1: Connect as admin to search for user
            if not self.connect():
                return {'success': False, 'message': 'LDAP server unavailable'}
            
            # Step 2: Search for the user
            search_filter = f"(uid={username})"
            search_base = f"ou=Users,{self.base_dn}"
            
            try:
                result = self.conn.search_s(
                    search_base, 
                    ldap.SCOPE_SUBTREE, 
                    search_filter, 
                    ['cn', 'mail', 'title']  # Get title attribute
                )
            except ldap.LDAPError as e:
                self.disconnect()
                return {'success': False, 'message': f'User not found: {username}'}
            
            if not result:
                self.disconnect()
                return {'success': False, 'message': 'Invalid username'}
            
            user_dn = result[0][0]
            user_attrs = result[0][1]
            
            # Step 3: CHECK ACCOUNT STATUS BEFORE AUTHENTICATION
            account_status = user_attrs.get('title', [b'ACTIVE'])[0].decode('utf-8')
            
            print(f"DEBUG: User {username} has status: {account_status}")  # Debug line
            
            normalized_status = account_status.upper()
            if normalized_status in ('DISABLED', 'LOCKED', 'INACTIVE'):
                self.disconnect()
                return {
                    'success': False, 
                    'message': f'Account is {normalized_status}. Contact administrator.'
                }
            
            # Step 4: Disconnect admin connection
            self.disconnect()
            
            # Step 5: Try to bind as the user to verify password
            try:
                user_conn = ldap.initialize(self.ldap_server)
                user_conn.protocol_version = ldap.VERSION3
                user_conn.simple_bind_s(user_dn, password)
                user_conn.unbind_s()
                
                return {
                    'success': True,
                    'message': 'Authentication successful',
                    'user_dn': user_dn
                }
            except ldap.INVALID_CREDENTIALS:
                return {'success': False, 'message': 'Invalid password'}
            except ldap.LDAPError as e:
                return {'success': False, 'message': f'Authentication error: {str(e)}'}
                
        except Exception as e:
            self.disconnect()
            return {'success': False, 'message': f'Error: {str(e)}'}
    
    def get_user_info(self, username):
        try:
            if not self.connect():
                return None
            search_filter = f"(uid={username})"
            search_base = f"ou=Users,{self.base_dn}"
            result = self.conn.search_s(search_base, ldap.SCOPE_SUBTREE, search_filter, ['cn', 'mail', 'uid', 'givenName', 'sn', 'title'])
            self.disconnect()
            if result:
                attrs = result[0][1]
                return {
                    'username': attrs.get('uid', [b''])[0].decode('utf-8'),
                    'full_name': attrs.get('cn', [b''])[0].decode('utf-8'),
                    'email': attrs.get('mail', [b''])[0].decode('utf-8'),
                    'first_name': attrs.get('givenName', [b''])[0].decode('utf-8'),
                    'last_name': attrs.get('sn', [b''])[0].decode('utf-8'),
                    'status': attrs.get('title', [b'ACTIVE'])[0].decode('utf-8')
                }
            return None
        except:
            self.disconnect()
            return None
    
    def get_user_groups(self, username):
        try:
            if not self.connect():
                return []
            user_dn = f"uid={username},ou=Users,{self.base_dn}"
            search_filter = f"(member={user_dn})"
            search_base = f"ou=Groups,{self.base_dn}"
            result = self.conn.search_s(search_base, ldap.SCOPE_SUBTREE, search_filter, ['cn'])
            self.disconnect()
            groups = []
            for dn, attrs in result:
                group_name = attrs.get('cn', [b''])[0].decode('utf-8')
                if group_name:
                    groups.append(group_name)
            return groups
        except:
            self.disconnect()
            return []
    
    def get_all_users(self):
        try:
            if not self.connect():
                return []
            search_filter = "(objectClass=inetOrgPerson)"
            search_base = f"ou=Users,{self.base_dn}"
            result = self.conn.search_s(search_base, ldap.SCOPE_SUBTREE, search_filter, ['uid', 'cn', 'mail', 'title'])
            self.disconnect()
            users = []
            for dn, attrs in result:
                users.append({
                    'username': attrs.get('uid', [b''])[0].decode('utf-8'),
                    'full_name': attrs.get('cn', [b''])[0].decode('utf-8'),
                    'email': attrs.get('mail', [b''])[0].decode('utf-8'),
                    'status': attrs.get('title', [b'ACTIVE'])[0].decode('utf-8')
                })
            return users
        except:
            self.disconnect()
            return []
    
    def get_all_groups(self):
        try:
            if not self.connect():
                return []
            search_filter = "(objectClass=groupOfNames)"
            search_base = f"ou=Groups,{self.base_dn}"
            result = self.conn.search_s(search_base, ldap.SCOPE_SUBTREE, search_filter, ['cn', 'description', 'member'])
            self.disconnect()
            groups = []
            for dn, attrs in result:
                members = attrs.get('member', [])
                groups.append({
                    'name': attrs.get('cn', [b''])[0].decode('utf-8'),
                    'description': attrs.get('description', [b''])[0].decode('utf-8'),
                    'member_count': len(members)
                })
            return groups
        except:
            self.disconnect()
            return []
