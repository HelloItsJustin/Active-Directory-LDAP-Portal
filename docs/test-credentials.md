# Test Credentials

## LDAP Admin (Service Account)
| Field | Value |
|---|---|
| Bind DN | cn=admin,dc=company,dc=local |
| Password | admin123 |
| Purpose | Application LDAP bind and sync operations |

## Web Portal Login - Active Users (15)
| # | Username | Password | Status | Groups |
|---|---|---|---|---|
| 1 | jdoe | Password123 | ACTIVE | IT-Department, Developers |
| 2 | jsmith | Password123 | ACTIVE | IT-Department, Management |
| 3 | ajohnson | Password123 | ACTIVE | HR-Department |
| 4 | bwilliams | Password123 | ACTIVE | Developers |
| 5 | cmartinez | Password123 | ACTIVE | Finance-Department |
| 6 | dbrown | Password123 | ACTIVE | HR-Department, Management |
| 7 | edavis | Password123 | ACTIVE | Developers |
| 8 | fgarcia | Password123 | ACTIVE | Finance-Department |
| 9 | glee | Password123 | ACTIVE | IT-Department |
| 10 | hwilson | Password123 | ACTIVE | Developers, IT-Department |
| 11 | itaylor | Password123 | ACTIVE | HR-Department |
| 12 | janderson | Password123 | ACTIVE | Management |
| 13 | kthomas | Password123 | ACTIVE | Finance-Department |
| 14 | lmartinez | Password123 | ACTIVE | Developers |
| 15 | mrodriguez | Password123 | ACTIVE | IT-Department |

## Disabled Accounts - For Testing Access Denial (5)
| # | Username | Password | Status | Expected Result |
|---|---|---|---|---|
| 16 | nclark | Password123 | DISABLED | Login denied - Account is disabled. Contact your administrator. |
| 17 | omoore | Password123 | DISABLED | Login denied - Account is disabled. Contact your administrator. |
| 18 | pwalker | Password123 | DISABLED | Login denied - Account is disabled. Contact your administrator. |
| 19 | qharris | Password123 | DISABLED | Login denied - Account is disabled. Contact your administrator. |
| 20 | rking | Password123 | DISABLED | Login denied - Account is disabled. Contact your administrator. |

## Database Direct Access
| Field | Value |
|---|---|
| Host | localhost |
| Port | 5432 |
| Database | ldap_portal |
| Username | ldap_admin |
| Password | LdapPortal123 |

> **Note:** The `ldap_admin` PostgreSQL role password was set via `ALTER USER ldap_admin WITH PASSWORD 'LdapPortal123'` during initial deployment. If authentication fails, re-run this command as the `postgres` superuser.

## Test Scenarios & Expected Results
| # | Scenario | Input | Expected Result | Logged In |
|---|---|---|---|---|
| 1 | Valid login | jdoe / Password123 | Dashboard access granted | auth.log SUCCESS |
| 2 | Invalid password | jdoe / wrongpass | Invalid credentials (401) | auth.log FAILED |
| 3 | Disabled account | nclark / Password123 | Account is disabled (403) | auth.log DENIED |
| 4 | LDAP unavailable | sudo systemctl stop slapd | LDAP server is unavailable (503) | error.log |
| 5 | Multi-group user | jdoe / Password123 | Login succeeds, groups visible in dashboard | auth.log SUCCESS |
| 6 | JWT expiry | Wait 8 hours | Session expires, redirect to login | - |
| 7 | Delta sync detection | Modify any LDAP user attribute | Change detected and written to delta-sync.log | delta-sync.log UPDATE |
| 8 | Delta sync no changes | Trigger delta with up-to-date state | Completes cleanly, no log entries written | sync.log |

## Delta Sync State File
| Field | Value |
|---|---|
| Path | /var/lib/ldap-portal/last-delta-sync.state |
| Format | JSON — `{"last_sync_time": "<UTC ISO timestamp>", "saved_at": "<UTC ISO timestamp>"}` |
| Important | Timestamps must always be in **UTC**. Server runs IST (UTC+5:30) — the sync engine handles conversion automatically via `_save_sync_state()`. Manual edits must use UTC. |

## Test User Notes
- `jsmith` email has been modified during delta sync testing — current value may differ from initial seed
- To reset `jsmith` back to original: `ldapmodify` with `mail: jsmith@company.local`
