# WhatsApp marketing automation users module

Dec 30, 2026 · Abhinav

The users module lets an admin create and control staff accounts. The login itself belongs to the auth module.

**Status:** the backend is written in `apps/api/src/modules/users`. The staff pages come with the Admin portal.

## The six APIs

Only admins can use these APIs. All paths start with `/api/v1`.

| API | What it does | Answer |
| --- | --- | --- |
| `POST /users` | Creates a staff account | 201, the account and a temporary password |
| `GET /users` | Lists accounts, with search, filters and pages | 200, one page of accounts |
| `PATCH /users/{id}` | Renames, disables or enables an account | 200, the changed account |
| `POST /users/{id}/reset-password` | Gives a new temporary password | 200, the password |
| `POST /users/{id}/reset-otp` | Removes another admin’s OTP after a lost phone | 204, nothing |
| `GET /users/{id}/activity` | Shows what a user did, newest first | 200, one page of actions |

### Auth or users?

| Module | Job | Example |
| --- | --- | --- |
| auth | Login, logout, tokens, change own password | Ravi logs in |
| users | Create, disable and reset accounts | The admin creates Ravi’s account |

## How a request is checked

The login checks run before the users code. A staff member who calls one of these APIs gets 403, and nothing changes.

```mermaid
flowchart TD
  A[Request] --> B{From the right portal page?}
  B -- No --> X[403]
  B -- Yes --> C{Logged in, and account active?}
  C -- No --> Y[401]
  C -- Yes --> D{CSRF token correct?}
  D -- No --> X
  D -- Yes --> E{Admin?}
  E -- No --> X
  E -- Yes --> F{Temporary password already changed?}
  F -- No --> X
  F -- Yes --> G{Input correct?}
  G -- No --> Z[422]
  G -- Yes --> H[Users code runs]
  H --> I[Change and audit log saved together]
```

The CSRF token is checked only for requests that change something, not for `GET`.

## A staff account from start to end

The temporary password is shown once, to the admin, who gives it to the staff member personally.

```mermaid
sequenceDiagram
  participant A as Admin
  participant P as API
  participant D as PostgreSQL
  participant S as Staff member
  A->>P: Name and email
  P->>P: Make a random temporary password
  P->>D: Save the account with the password hash
  alt Email already used
    P-->>A: 422, nothing saved
  else Saved
    P-->>A: Account and temporary password
  end
  A->>S: Gives the temporary password
  S->>P: Logs in to the Staff portal
  P-->>S: Must change the password first
  S->>P: Sets an own password
  P-->>S: Full staff access
  Note over A,S: Later, the staff member leaves
  A->>P: Disable the account
  P->>D: Switch it off and end every login
  S->>P: Any request
  P-->>S: 401
```

## Rules of each API

### Create an account

- The name has 1 to 100 characters. The email is saved in small letters without spaces around it.
- An email can be used once, even if its account is disabled.
- Admins can create staff only. To allow admins too, change the `role` line in `create_user_validation.py`.
- The temporary password has 16 random characters, such as `k7mq-x2vd-9hfa-tw3n`, without letters and digits that look alike.

### List accounts

| Filter | Values |
| --- | --- |
| `search` | Part of a name or email |
| `role` | `admin` or `staff` |
| `is_active` | `true` or `false` |
| `page`, `page_size` | From page 1; 25 accounts a page, at most 100 |

The list never holds a password or its hash.

### Rename, disable or enable

- A rename does not end any login.
- Disabling ends every login at once. Enabling does not bring the old logins back, so the user logs in again.
- Accounts are never deleted, because the history must stay.

### Reset a password

- The old password stops working, every login ends, and the 15-minute lock is removed.
- The user must set a new password at the next login.
- A disabled account stays disabled, and an admin’s OTP stays as it was.

### Reset OTP

- It works only on admin accounts, because staff have no OTP.
- The old OTP and recovery codes are deleted, and every login ends. The admin sets up OTP again at the next login.

### See activity

- It shows what the user did, not what others did to the account.
- To get older actions, send `next_before` from the last answer as `before`.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 401 | `not_logged_in` | No login, or the admin’s own account was just disabled |
| 403 | `not_allowed` | The user is not an admin |
| 403 | `csrf_failed` | The CSRF token is missing or wrong |
| 404 | `not_found` | No account has this ID |
| 422 | `wrong_input` | A field is missing, wrong or not known |
| 422 | `email_in_use` | Another account has this email |
| 422 | `own_account` | Admins cannot disable or reset their own account |
| 422 | `no_otp` | The account is a staff account |

## Stored data

The module needs no tables of its own. It uses `users`, the login tables of the auth module, and `audit_logs`.

| Action in the audit log | Saved when |
| --- | --- |
| `user.created` | An account is created |
| `user.renamed` | The name really changed |
| `user.disabled`, `user.enabled` | The account was switched off or on |
| `user.password_reset` | An admin reset a password |
| `user.otp_reset` | An admin reset OTP |

Each entry has the admin, the account, the time and the IP address. It never holds a password.

## Safety rules

- **All or nothing:** the change and its audit log entry are saved together, or not at all.
- **Always one admin:** admins cannot disable themselves. Two admins who disable each other at the same moment are handled one after the other, so one stays active.
- **Same email at the same moment:** the database accepts only one of the two accounts.
- **Passwords:** the temporary password appears only in the answer. The database keeps its Argon2id hash, and the logs keep nothing.

If the only admin loses the password or phone, use `reset-password` or `reset-otp` on the server. The steps are in [local-setup.md](../guides/local-setup.md).

## Tests

72 of the 298 backend tests cover this module, and CI runs all of them on every pull request. They are in `apps/api/tests`, in the `modules/users` folders.

| Test file | What it proves |
| --- | --- |
| `test_access.py` | Only admins get in, on every API |
| `test_create_user.py` | First login, hash only, one account per email |
| `test_list_users.py` | Search, filters, pages, nothing private |
| `test_change_user.py` | Rename, disable, enable and both resets |
| `test_user_activity.py` | Only this user’s actions, pages without gaps |
| `test_temporary_password.py` | Random and easy to read |

## Code

| Folder in `apps/api/src/modules/users` | Contents |
| --- | --- |
| `router.py` | The six addresses |
| `validations`, `dto` | What comes in and what goes out |
| `controllers` | One file per API |
| `services` | The rules; `change_account_service.py` holds the checks shared by every change |
| `repositories` | Database queries |
| `utils` | The temporary password |
