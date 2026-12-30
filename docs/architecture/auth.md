# WhatsApp marketing automation auth design

Dec 30, 2026 · Abhinav

Admins log in with an email, a password and a 6-digit OTP from a phone app. Staff log in with an email and password. Short-lived tokens in secure cookies keep them logged in, and the backend checks every request against the database.

**Status:** the backend is written in `apps/api/src/modules/auth`. The login pages come with the portals.

## How it works

One auth module serves both portals. An admin account works only in the Admin portal, and a staff account works only in the Staff portal.

| Topic | Rule |
| --- | --- |
| First admin | Created by a command on the server |
| Staff accounts | Created by an admin, with a temporary password that must be changed at first login |
| Public sign-up | None |
| Forgotten password | Only an admin can reset it; staff cannot reset their own password |
| Customers | Have no accounts and never log in |

### Changing and resetting a password

|  | Change | Reset |
| --- | --- | --- |
| When | The user knows the password | The user forgot it |
| Who does it | The user, while logged in | Only an admin |
| Old password needed | Yes | No |
| API | POST /auth/change-password | POST /users/{id}/reset-password |
| Result | The user’s other logins end | All the user’s logins end, and a temporary password is shown once to the admin |

The login page has no “Forgot password” link. It tells staff to ask an admin. After a reset, the user must set a new password at the next login.

Another admin resets an admin’s password. If there is only one admin, a command on the server does it. A password reset never removes an admin’s OTP.

### The two tokens

|  | Access token | Refresh token |
| --- | --- | --- |
| Job | Proves who is calling an API | Gets a new access token |
| Type | Signed JWT | Long random text |
| Where the browser keeps it | HttpOnly cookie | HttpOnly cookie, sent only to auth addresses |
| What the database keeps | Nothing | Its hash, never the token |

### Time limits

|  | Admin | Staff |
| --- | --- | --- |
| Access token | 15 minutes | 15 minutes |
| Logged out after no use | 1 hour | 8 hours |
| Longest login | 12 hours | 7 days |

The portal renews the access token in the background, so people do not notice it.

## Login flow

A staff login needs four checks, and an admin login needs a fifth: the OTP code.

![Login flow: An admin needs a password and an OTP code](../images/auth-login.png)

The answer never says which part was wrong, so nobody can find out which emails have an account or which accounts are admins. The backend also does the slow password check when the email does not exist, so the response time gives no hint.

Five wrong passwords lock the account for 15 minutes. Someone who knows a staff email could cause this lock on purpose, and it ends by itself.

An admin sees the OTP page only after the correct password. No tokens are given until the code is also correct.

## OTP for admins

The OTP comes from an authenticator app such as Google Authenticator or Microsoft Authenticator. It is free, works without internet on the phone and does not depend on SMS or email.

### First login

1. The admin enters the correct email and password.
2. The page shows a QR code, and the admin scans it with the app.
3. The admin types the 6-digit code to prove it works.
4. The page shows 10 recovery codes once. The admin keeps them somewhere safe, away from the phone.

### Every later login

1. Email and password.
2. The current 6-digit code, or one recovery code if the phone is not available.

### Rules

| Rule | Value |
| --- | --- |
| New code | Every 30 seconds |
| Phone clock difference allowed | One code earlier or later |
| Same code used twice | Refused |
| Time to enter the code after the password | 5 minutes |
| Wrong codes | 5, then the account locks for 15 minutes |
| Recovery codes | Each works once |
| Storage | The app secret is encrypted, and recovery codes are hashed |
| Skipping OTP | Not possible for an admin, and there is no “remember this device” |

If an admin loses the phone and the recovery codes, another admin resets the OTP. If there is no other admin, a command on the server does it. Every reset is recorded and ends that person’s logins.

## Token rotation flow

Each refresh token works once. If someone copies one, the thief and the real user will both try to use it, and the second use gives the theft away.

![Token rotation flow: Using an old refresh token ends the whole login](../images/auth-token-rotation.png)

The 10-second allowance exists because two open tabs can refresh at the same moment. During those 10 seconds, a copied token would not be noticed.

## Every request

Authentication asks who the person is. Authorization asks what they may do. Both run on every protected request, not only at login.

![Authentication and authorization on every request: Six checks run before any protected API](../images/auth-every-request.png)

The role is read from the database, never from the browser. The ownership check applies to records such as campaigns, where staff see only their own.

An API with no access rule does not start. If a developer forgets to say who may use a new API, the backend refuses to run until it is fixed.

## Security protections

| Attack | Protection |
| --- | --- |
| Guessing passwords | 10 tries a minute from one address, and a 15-minute lock after 5 wrong passwords |
| Stolen or guessed admin password | The password is not enough without the OTP code |
| Guessing or reusing an OTP code | 5 wrong codes lock the account, and each code works once |
| Weak passwords | At least 12 characters, and not the same as the email or the old password |
| Stolen database | Passwords are Argon2id hashes, refresh tokens and recovery codes are hashes, and OTP secrets are encrypted with a key kept outside the database |
| Finding which emails exist | One answer and a similar response time for every failure |
| Harmful script stealing a token (XSS) | HttpOnly cookies, which page code cannot read |
| Another website acting for the user (CSRF) | SameSite cookies, a check of where the request came from, and a CSRF token |
| Copied refresh token | Works once; a second use ends the login and alerts the admin |
| Fake or changed access token | Signature check with one fixed algorithm, plus a database check |
| Reading traffic on the network | HTTPS only in production |
| Planting a known login (session fixation) | Every login creates a new session and new tokens |
| Staff opening admin features | Role check in the backend for every API |
| Staff opening another person’s record | Ownership check in the backend |
| Disabled staff staying logged in | Account is checked on every request, so access stops at once |
| Old logins after a password change | All the user’s other logins end |
| Sending extra fields such as role | Unknown fields are refused |
| SQL injection | SQLAlchemy sends values separately from the SQL |
| Secrets in logs or error messages | Passwords and tokens are never logged; users see a simple message |
| Denying an action | Logins, locks, password changes and OTP changes are recorded in a log the app cannot edit |

## How safe it is

The design is strong enough for an internal company tool with a small team. It is not at the level of a bank, which would add login that cannot be phished, such as passkeys, and regular outside security testing. No system is completely safe.

| Threat | Level | Why |
| --- | --- | --- |
| Password guessing over the internet | Strong | Limits, locks and long passwords work together |
| Leaked database | Strong | Good passwords are very slow to recover from Argon2id, and token hashes cannot be used |
| Staff trying to get admin rights | Strong | Checked in the backend on every request |
| Other websites acting for a user | Strong | Three separate protections |
| Stolen refresh token | Good | Noticed when both sides use it, apart from the 10-second allowance |
| Stolen access token | Good | Works for at most 15 minutes, or until the login ends |
| Harmful script running inside the portal | Partial | It cannot read the tokens, but it could act while the page is open |
| Locking an account on purpose | Partial | The lock ends after 15 minutes |
| Admin password given away by phishing | Partial | A stolen password alone fails, but a fake page could also ask for the code and use it at once |
| Staff password given away by phishing | Weak | Staff have no OTP in version 1, so a correct password is enough |
| Infected staff computer | Not covered | Harmful software can use an open login |
| Very large traffic attack (DDoS) | Not covered | Needs an outside service such as Cloudflare |
| Someone with full access to the server | Not covered | They can read the secrets; protect the server itself |

The next improvements would be OTP for staff, then passkeys for admins.

## APIs, tables and settings

All paths start with /api/v1.

| API | Who can use it | Purpose |
| --- | --- | --- |
| POST /auth/login | Anyone with an account | Log in |
| POST /auth/otp/setup | Admin, after the password | Get the QR code at first login |
| POST /auth/otp/confirm | Admin, after the password | Prove the app works, get recovery codes and finish the login |
| POST /auth/otp/verify | Admin, after the password | Finish a login with a code or recovery code |
| POST /auth/refresh | Anyone with a valid refresh token | Get new tokens |
| POST /auth/logout | Anyone | End this login and clear the cookies |
| GET /auth/me | Admin, staff | Show who is logged in |
| POST /auth/change-password | Admin, staff | Change own password |

Until a temporary password is changed, the user can use only these eight APIs. The users module also gets an admin-only API, POST /users/{id}/reset-otp.

| Table | What auth stores |
| --- | --- |
| users | Name, email, password hash, role, active or disabled, lock time |
| user\_sessions | Each login, its portal, address, browser and end time |
| refresh\_tokens | Hash of each refresh token, when it ends and when it was used |
| login\_challenges | Logins waiting for an OTP code, for up to 5 minutes |
| user\_otp | Encrypted app secret and the last code used |
| recovery\_codes | Hash of each recovery code and when it was used |
| audit\_logs | Logins, locks, logouts, password changes and OTP changes |
| alerts | Reused refresh tokens |

| Setting | Secret | Purpose |
| --- | --- | --- |
| DATABASE\_URL | Yes | Database address |
| JWT\_SECRET | Yes | Signs access tokens; at least 43 random characters |
| OTP\_ENCRYPTION\_KEY | Yes | Encrypts OTP secrets; if it is lost, every admin must set up OTP again |
| ENVIRONMENT | No | development or production; production allows only HTTPS |
| ADMIN\_PORTAL\_ORIGIN | No | Address of the Admin portal |
| STAFF\_PORTAL\_ORIGIN | No | Address of the Staff portal |

Changing JWT\_SECRET makes every access token invalid at once. Portals then get new ones with their refresh tokens.

## Before real customers are added

- [ ] Automated tests cover every branch in the three flows and the OTP rules
- [ ] Production has HTTPS and its own JWT\_SECRET, OTP\_ENCRYPTION\_KEY and database password
- [ ] The company’s PostgreSQL is not open to the internet
- [ ] Daily backups run, and one restore has been tested
- [ ] OTP\_ENCRYPTION\_KEY is kept in a safe place, separate from the backups
- [ ] Every admin has set up OTP and stored the recovery codes
- [ ] Someone who did not build it has reviewed the security
- [ ] Staff know never to share a password or a temporary password in a group chat

## Not in version 1

- OTP for staff, and passkeys
- Self-service password reset
- A page where users see and end their own logins
- Login with Google or Microsoft

## Open decisions

1. Should staff also use OTP, or only admins? This design has it for admins only.
2. How many admins will there be? At least two are recommended, so one can reset the other.
