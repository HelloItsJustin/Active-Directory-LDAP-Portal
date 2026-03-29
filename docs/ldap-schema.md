# LDAP Schema & Directory Structure

## Server Details
- **Server**: OpenLDAP
- **Host**: localhost:389
- **Base DN**: dc=company,dc=local
- **Secure (LDAPS)**: Port 636 (TLS enabled)
- **Bind DN**: cn=admin,dc=company,dc=local

## Directory Tree
dc=company,dc=local
├── ou=Users           # All user accounts
├── ou=Groups          # All group definitions
└── ou=ServiceAccounts # Application/service accounts

## Organizational Units
| OU | DN | Purpose |
|---|---|---|
| Users | ou=Users,dc=company,dc=local | Stores all user accounts |
| Groups | ou=Groups,dc=company,dc=local | Stores all group definitions |
| ServiceAccounts | ou=ServiceAccounts,dc=company,dc=local | App service accounts |

## Service Accounts
| Account | DN | Purpose |
|---|---|---|
| ldap-app-svc | cn=ldap-app-svc,ou=ServiceAccounts,dc=company,dc=local | Application LDAP bind account |

## User Object Class: inetOrgPerson
| LDAP Attribute | Description | Example |
|---|---|---|
| uid | Username (login) | jdoe |
| cn | Full display name | Jane Doe |
| givenName | First name | Jane |
| sn | Last name | Doe |
| mail | Email address | jdoe@company.local |
| title | Account status (ACTIVE/DISABLED) | ACTIVE |
| uidNumber | Unique numeric ID | 1001 |
| userPassword | Hashed password (LDAP only, never synced to app DB) | {SSHA}... |

## Group Object Class: groupOfNames
| LDAP Attribute | Description | Example |
|---|---|---|
| cn | Group name | IT-Department |
| description | Group description | IT Staff |
| member | List of member DNs | uid=jdoe,ou=Users,... |

## Groups Defined
| Group | DN |
|---|---|
| IT-Department | cn=IT-Department,ou=Groups,dc=company,dc=local |
| HR-Department | cn=HR-Department,ou=Groups,dc=company,dc=local |
| Finance-Department | cn=Finance-Department,ou=Groups,dc=company,dc=local |
| Management | cn=Management,ou=Groups,dc=company,dc=local |
| Developers | cn=Developers,ou=Groups,dc=company,dc=local |

## Dummy Users (20 Total) with Group Assignments
| # | Username | Status | Groups |
|---|---|---|---|
| 1 | jdoe | ACTIVE | IT-Department, Developers |
| 2 | jsmith | ACTIVE | IT-Department, Management |
| 3 | ajohnson | ACTIVE | HR-Department |
| 4 | bwilliams | ACTIVE | Developers |
| 5 | cmartinez | ACTIVE | Finance-Department |
| 6 | dbrown | ACTIVE | HR-Department, Management |
| 7 | edavis | ACTIVE | Developers |
| 8 | fgarcia | ACTIVE | Finance-Department |
| 9 | glee | ACTIVE | IT-Department |
| 10 | hwilson | ACTIVE | Developers, IT-Department |
| 11 | itaylor | ACTIVE | HR-Department |
| 12 | janderson | ACTIVE | Management |
| 13 | kthomas | ACTIVE | Finance-Department |
| 14 | lmartinez | ACTIVE | Developers |
| 15 | mrodriguez | ACTIVE | IT-Department |
| 16 | nclark | DISABLED | IT-Department |
| 17 | omoore | DISABLED | HR-Department |
| 18 | pwalker | DISABLED | Finance-Department |
| 19 | qharris | DISABLED | Developers |
| 20 | rking | DISABLED | Management |

Note: Users 1, 2, 6, 10 are assigned to multiple groups to satisfy the
SOW requirement of assigning users to multiple groups.
