# WhatsApp marketing automation TRD

Dec 29, 2026 · Abhinav

This is the technical design for the [WhatsApp marketing automation PRD](../product/prd.md): one Python backend, one database, one message queue, background workers and two portals.

## Architecture

All services run on one server. Only Caddy is reachable from the internet.

![System architecture: One public entry point protects every service](../images/system-architecture.png)

The portals are two React apps. Caddy serves their built files, and the browser then calls the backend through Caddy. The portals never read the database or call Meta. Every rule lives in the backend, so hiding a button in React is never the only protection.

## Services and settings

| Service | Technology | Job |
| --- | --- | --- |
| caddy | Caddy | HTTPS certificates, routing and serving the portal files |
| api | Python, FastAPI, Uvicorn, SQLAlchemy, Pydantic | Business rules, login, webhook |
| sender | Same Python code, separate consumer process | Takes send tasks and calls Meta |
| admin-portal | React, TypeScript, Vite | Admin screens |
| staff-portal | React, TypeScript, Vite | Staff screens |
| db | PostgreSQL | The permanent record of all data and statuses |
| rabbitmq | RabbitMQ | Hands tasks to the consumers |
| dispatcher | Same Python code, separate producer process, one copy only | Starts scheduled campaigns and puts waiting work into RabbitMQ |
| event-processor | Same Python code, separate consumer process | Handles statuses, STOP and automatic replies |

### Portals

| Need | Choice |
| --- | --- |
| Pages and routing | React Router |
| Loading and refreshing data | TanStack Query |
| Forms and checks | React Hook Form and Zod |
| Styling and components | Tailwind CSS and shadcn/ui |
| API types | Generated from FastAPI’s OpenAPI file, so both sides stay in step |
| Shared code | One shared package for components, login and API calls |

Each portal has its own address, such as admin.company.com and staff.company.com. Campaign progress refreshes every 5 seconds while a campaign is sending.

Alembic manages database changes, and httpx makes the calls to Meta. All package versions are pinned in a lock file when the project is created.

Settings come from environment variables:

| Setting | Secret | Purpose |
| --- | --- | --- |
| DATABASE\_URL | Yes | Database connection |
| JWT\_SECRET | Yes | Signs access tokens |
| OTP\_ENCRYPTION\_KEY | Yes | Encrypts the OTP secrets |
| ADMIN\_PORTAL\_ORIGIN, STAFF\_PORTAL\_ORIGIN | No | Addresses of the two portals |
| WHATSAPP\_ACCESS\_TOKEN | Yes | Calls Meta |
| META\_APP\_SECRET | Yes | Checks webhook signatures |
| WEBHOOK\_VERIFY\_TOKEN | Yes | Webhook setup check |
| WHATSAPP\_PHONE\_NUMBER\_ID | No | Sending number |
| WHATSAPP\_MESSAGING\_ACCOUNT\_ID | No | Loads templates. Older Meta pages call it the WABA ID |
| GRAPH\_API\_VERSION | No | Meta API version, pinned and upgraded on purpose |
| MARKETING\_RATE\_INR | No | Cost estimate, currently 0.8631 before GST |
| MAX\_MARKETING\_PER\_7\_DAYS | No | Limit per contact, proposed value 2 |
| REQUIRE\_ADMIN\_APPROVAL | No | Off, as in the PRD; on means an admin must approve each campaign |
| RABBITMQ\_URL | Yes | Queue connection |

## Database

Times are stored in UTC and shown in Indian time. Every table also has an ID, a created time and an updated time.

| Table | Main columns | Key rule |
| --- | --- | --- |
| users | name, email, password\_hash, role, is\_active, must\_change\_password | Email is unique; role is admin or staff |
| contacts | name, phone, whatsapp\_user\_id, consent\_status, opted\_out\_at | Phone is unique, digits only with country code |
| consent\_events | contact\_id, action, source, proof\_note, user\_id | Rows are only added, never edited |
| tags, contact\_tags | name; contact\_id, tag\_id | One row per contact and tag |
| imports | file\_name, user\_id, total, added, merged, rejected | Rejected rows keep a reason |
| templates | meta\_id, name, language, category, status, body, variables | Name and language are unique together |
| campaigns | name, template\_id, audience, variable\_map, status, scheduled\_at, created\_by, approved\_by | Audience is fixed when the campaign is confirmed |
| messages | campaign\_id, contact\_id, wamid, status, error\_code, attempts, status times | Campaign and contact are unique together; wamid is unique |
| webhook\_events | event\_key, payload, received\_at, processed\_at | Event key is unique |
| audit\_logs | user\_id, action, record, details, ip\_address | Rows are only added, never edited |
| auto\_reply\_rules | name, keywords, language, reply\_text, action, is\_active | A keyword belongs to one active rule per language |
| inbound\_messages | contact\_id, wamid, type, text, received\_at, reply\_wamid, reply\_status | wamid is unique, so each message gets at most one reply |
| follow\_ups | contact\_id, assigned\_to, reason, note, status, closed\_at | One open follow-up per contact |

The unique campaign and contact pair is what stops a customer getting the same campaign twice.

**Campaign statuses:** draft, pending approval, scheduled, sending, paused, completed, cancelled.

**Message statuses:** queued, sending, accepted, sent, delivered, read, failed, skipped, unknown.

## Backend API

All paths start with /api/v1 except the webhook and health check. Staff requests for campaigns and reports return only their own.

| Method and path | Access | Purpose |
| --- | --- | --- |
| POST /auth/login, /auth/refresh, /auth/logout | Public | Log in, get new tokens, log out of one portal |
| POST /auth/otp/setup, /auth/otp/confirm, /auth/otp/verify | Admin, after the password | Set up or check the 6-digit code |
| GET /auth/me | Admin, staff | Who is logged in |
| POST /auth/change-password | Admin, staff | Change own password |
| GET, POST /users | Admin | List or create staff accounts |
| PATCH /users/{id} | Admin | Rename, disable or enable an account |
| POST /users/{id}/reset-password, /users/{id}/reset-otp | Admin | New temporary password, or remove OTP after a lost phone |
| GET /users/{id}/activity | Admin | See a staff member’s activity |
| GET, POST /contacts | Admin, staff | Search or add contacts |
| POST /contacts/import | Admin, staff | Upload Excel or CSV |
| POST /contacts/{id}/consent | Admin, staff | Record consent with its source |
| POST /contacts/{id}/opt-out | Admin, staff | Record an opt-out |
| POST /contacts/{id}/reverse-opt-out | Admin | Restore consent, with a required reason |
| GET /contacts/export | Admin | Download customer data |
| DELETE /contacts/{id} | Admin | Erase a customer’s personal data |
| GET /templates | Admin, staff | List approved templates |
| POST /templates/sync | Admin | Reload templates from Meta |
| GET, POST /campaigns | Admin, staff | List or create campaigns |
| GET /campaigns/{id}/preview | Admin, staff | Eligible count, sample message and estimated cost |
| POST /campaigns/{id}/test | Admin, staff | Send to one consented test number |
| POST /campaigns/{id}/confirm | Admin, staff | Send now, schedule or request approval |
| POST /campaigns/{id}/approve | Admin | Approve, when approval is switched on |
| POST /campaigns/{id}/pause, /resume, /cancel | Admin, staff for own | Control a campaign |
| GET /campaigns/{id}/report | Admin, staff for own | Results, with CSV export |
| GET /settings/whatsapp | Admin | Connection status, quality and daily limit, never the token |
| POST /settings/whatsapp/resume | Admin | Start sending again after an emergency stop |
| GET, POST /webhooks/whatsapp | Meta only | Setup check, statuses and replies |
| GET /health | Monitoring | Service check |
| GET, POST, PATCH /auto-replies | Admin | View and edit automatic replies |
| GET /follow-ups, POST /follow-ups/{id}/close | Admin, staff for own | See customers who need a person, and close with a note |

Smaller supporting APIs, such as tags, alerts, import results and the dashboard, are listed with all 56 APIs in [folder-structure.md](folder-structure.md).

When an erased customer had opted out, the system keeps only a one-way keyed hash of the phone number, so a later import cannot message them again.

## Message queue

RabbitMQ separates the work that creates a task from the work that does it. PostgreSQL stays the permanent record, so losing the queue never loses a message.

| Queue | Producer | Consumer | Task |
| --- | --- | --- | --- |
| messages.send | dispatcher | sender | Send one WhatsApp message |
| webhooks.process | dispatcher | event-processor | Handle one status or customer reply |
| tasks.failed | RabbitMQ, automatically | Admin review | Tasks that failed repeatedly |

### How a task moves

1. The backend saves the work in PostgreSQL first. It never writes to the queue directly.
2. The dispatcher finds saved work about once a second and publishes a task. RabbitMQ confirms receipt, and the dispatcher records the time in `published_at`.
3. A consumer takes the task, does the work, saves the result and only then acknowledges it.
4. If a consumer stops before acknowledging, RabbitMQ gives the task to another one.

Saving first and publishing second is called the outbox pattern. It prevents a campaign from being saved but never sent, or sent but never saved.

### Rules

- **Duplicates are expected:** RabbitMQ can deliver a task twice. The sender must first change the message from queued to sending in PostgreSQL, and only one consumer can do that.
- **Sending pace:** only the dispatcher controls speed and the daily limit, so adding consumers cannot break either one.
- **Survives a restart:** queues are durable quorum queues, and tasks are stored on disk.
- **Small tasks:** a task carries only a record ID, never a name, phone number or message text.
- **Failed tasks:** after 5 more failed deliveries, a task moves to tasks.failed and the admin is alerted.
- **Queue lost:** tasks not finished within 10 minutes are published again from PostgreSQL. A message already marked sending or unknown is never sent again.
- **Access:** RabbitMQ and its management page are not open to the internet.

The free test uses the same RabbitMQ setup in Docker on one computer.

## Campaign sending

The sender sends each message at most once. When the result is unclear, it flags the message instead of trying again.

1. Confirming a campaign creates one queued message per eligible contact, in a single database transaction.
2. The dispatcher checks the daily limit and publishes tasks to RabbitMQ at the allowed pace. If the limit is reached, messages stay queued in PostgreSQL until capacity returns.
3. A sender takes the task and locks the message row. If the message is no longer queued, it drops the task.
4. It checks again that the campaign is active, the contact has consent and has not opted out, and the 7-day limit is not reached. A contact that fails is marked skipped, with the reason. A paused campaign’s message stays queued.
5. It saves the status as sending, then calls `POST /{version}/{phone_number_id}/messages` with the template. The internal message ID goes in `biz_opaque_callback_data`.
6. A successful reply saves Meta’s message ID (wamid) and the status accepted. The sender then acknowledges the task.
7. A timeout, or a sender crash during sending, sets the status to unknown. A later webhook carrying the internal ID corrects it. Anything still unknown after 24 hours is shown to the admin.

### Daily limit

The limit counts different people messaged in a rolling 24 hours, and [all numbers in the Meta account share it](https://developers.facebook.com/documentation/business-messaging/whatsapp/messaging-limits). The dispatcher reads the current limit from Meta every hour and counts recent recipients from the messages table. The proposed sending speed is 5 messages a second.

### Error handling

| Meta error | Meaning | Action |
| --- | --- | --- |
| 4, 80007, 130429, 131056 | Sending too fast | Try up to 5 times with longer waits |
| 2, 131000, 131016 | Unknown error or service unavailable | Try up to 3 times with longer waits |
| 131026, 131049 and others about one customer | Cannot be delivered to this person now | Mark failed, no retry |
| 131050 | Customer stopped marketing messages | Mark failed and record an opt-out |
| 132000, 132001, 132007, 132015, 132016 | Template missing, changed, not approved or paused | Pause the campaign and alert the admin |
| 131042 | Payment problem | Pause all campaigns and alert the admin |
| 131048, 368, 131031 | Number or account restricted | Pause all campaigns and alert the admin |
| 0, 190 | Access token expired or invalid | Pause all campaigns and alert the admin |
| Any other code | Not known to us | Mark this one failed, pause the campaign and alert the admin |

The complete list is in [messages.md](messages.md). Meanings come from [Meta’s error code list](https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes). Retries happen only after Meta clearly returns one of these errors.

## Webhook

The webhook saves each event first and processes it afterwards, so a slow task never blocks Meta.

1. **Setup:** a GET request returns `hub.challenge` only when `hub.verify_token` matches.
2. **Signature:** each POST is checked with HMAC-SHA256 of the raw body and the App Secret, against the `X-Hub-Signature-256` header. A mismatch returns 403.
3. **Save:** the event is stored and the endpoint returns 200. Meta [retries failed deliveries for up to 7 days](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/overview), and duplicates can arrive.
4. **Process:** the event-processor takes each saved event through RabbitMQ. Incoming messages are unique by message ID, and statuses by message ID plus status.

### Statuses

Events can arrive out of order, so a status only moves forward: accepted, sent, delivered, read. A late “sent” never replaces “delivered”.

### Opt-outs

Any of these records an opt-out and skips the customer’s queued messages:

- A reply that is only a STOP word in English or Hindi, ignoring capitals, spaces and punctuation. The list is in [webhooks.md](webhooks.md)
- A stop event from Meta’s [user\_preferences webhook](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/user_preferences)
- Error 131050 on a send
- An opt-out entered by staff

A “resume” event from Meta does not restore consent by itself. An admin must do that.

### Matching customers

A customer with a WhatsApp username may reply without a phone number in the webhook. Meta always sends a [business-scoped user ID](https://developers.facebook.com/documentation/business-messaging/whatsapp/business-scoped-user-ids), so the system saves it on the contact when it first appears with a known message or number. Replies are matched by that ID first, then by phone, then by the message they answer. A STOP from an unknown number is saved as a hash, so the number starts as opted out if it is added later. Without a number, the admin gets an alert.

### Automatic replies

The event-processor checks each customer message in this order: STOP, open follow-up, request for a person, keyword or button match, then the menu. The [flow document](../product/app-flow.md) shows every branch, and [auto-replies.md](auto-replies.md) has the details.

A reply is sent as free-form text only within 24 hours of the customer’s message, and at most 5 times per customer in an hour. An unclear send result is marked unknown and not resent. Version 1 has no chat inbox, so staff answer follow-ups by phone.

## Login and security

- **Passwords:** hashed with Argon2id. A temporary password must be changed at first login.
- **Failed logins:** 5 wrong attempts lock the account for 15 minutes.
- **OTP:** admins also enter a 6-digit code from an authenticator app. Staff do not.
- **Tokens:** an access token lasts 15 minutes. A refresh token gets a new pair and works once. If an old one is used again, that login ends and admins get an alert.
- **Login length:** admins are logged out after 1 hour without use or 12 hours in total. Staff are logged out after 8 hours without use or 7 days in total.
- **Cookies:** tokens are kept in Secure, HttpOnly, SameSite cookies, never in browser storage. Each portal has its own cookies, and a staff account cannot get one for the Admin portal.
- **Password reset:** only an admin can reset a password. There is no "Forgot password" link.
- **Disabling an account:** the backend checks the account on every request, so access stops at once.
- **First admin:** created by a command on the server, not through a web page.
- **Secrets:** kept in the server’s environment file, readable only by the service account, and hidden from logs and API responses.
- **Uploads:** only .xlsx and .csv, up to 10 MB, and checked before reading.
- **Exports:** cells starting with =, +, - or @ are escaped, so a file cannot run formulas in Excel.
- **Logs:** phone numbers show only the last 4 digits.
- **API test page:** /docs is turned off in production.

The full design is in [auth.md](auth.md).

Requests that change data also carry a CSRF token. The portals send a content security policy that blocks scripts from other sites.

## Environments and operations

The same code runs in both environments. Only the settings change.

| Item | Free test | Production |
| --- | --- | --- |
| Runs on | Developer’s computer, Docker Compose | Linux server, Docker Compose |
| WhatsApp number | Meta’s test number, up to 5 recipients | Company number |
| Webhook address | Free tunnel such as ngrok or Cloudflare Tunnel | Company domain with HTTPS |
| Access token | Temporary token | Permanent system user token |
| Customer data | Made-up contacts plus one consenting tester | Real customers |

### Free online demo on Oracle Cloud

The demo runs on one Oracle Always Free Arm server. The first tests run on the developer’s computer, and real customers use a paid server.

![Deployment architecture on Oracle Cloud: One free Oracle server can run the whole system](../images/deployment-architecture.png)

| Stage | Runs on | Hosting cost |
| --- | --- | --- |
| Build and first test | Developer’s computer with a free tunnel | ₹0 |
| Online demo | Oracle Always Free | ₹0 |
| Real customers | Paid server, or Oracle Pay As You Go | Paid by the company |

The free server has 2 OCPUs and 12 GB of memory, with 200 GB of storage in total. Oracle may take back a server that stays under 20% CPU, network and memory use for 7 days, and new servers are not always available ([Oracle Always Free limits](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)). For that reason, a backup is kept outside Oracle even for the demo.

Only ports 80 and 443 are open to everyone. Server login (SSH) is limited to the developer’s own address and uses a key, not a password. All Docker images are built for Arm processors.

### Project folders

The project is split into separate modules, and each API has its own controller, service, repository, validation and DTO file. The complete list of files is in [folder-structure.md](folder-structure.md).

```
whatsapp-marketing/
  apps/
    api/
      src/
        core/              starts the application
        shared/            settings, database, queue, WhatsApp, logs
        modules/           one folder per feature
        workers/           dispatcher, sender, event processor
      migrations/          Alembic
      tests/
    admin-portal/          React
    staff-portal/          React
  packages/                ui, api-client and shared screens
  infrastructure/          Caddy, RabbitMQ, Oracle
  scripts/
  docs/
  e2e/
```

| Layer in a module | Job |
| --- | --- |
| router | Address and who may use it |
| validations | Check the input with Pydantic |
| controllers | Read the request and return the answer |
| services | Business rules |
| repositories | Database queries |
| dto | Shape of the answer |
| constants, events, jobs, utils | In every module; empty until needed |

The ORM is SQLAlchemy 2.0 with the psycopg 3 driver. It supports the row locking, partial unique indexes and transactions that prevent duplicate messages, and Alembic manages database changes.

The modules are auth, users, contacts, tags, imports, consent, templates, campaigns, messages, webhooks, auto\_replies, follow\_ups, reports, alerts, audit\_logs, whatsapp\_account and health. Version 2 adds an agent module.

### Operations

- **Backup:** encrypted daily database backup, kept 30 days in a second location. A restore is tested before launch.
- **Webhook data:** raw events are deleted after 30 days.
- **Monitoring:** Sentry records errors, and an outside service checks /health.
- **Alerts to admin:** campaign paused by an error, a worker or RabbitMQ stopped, tasks in tasks.failed, webhook silent during sending, or unknown messages after 24 hours.
- **Release:** tests pass, a backup is taken, database changes run, then services restart.

## Tests and acceptance

One real phone proves the connection. A fake Meta server, run locally, proves volume and failures at no cost.

| Test | Passes when |
| --- | --- |
| Real send | One consenting tester receives the template, and the report shows its delivery status |
| Real STOP | The tester replies STOP and the next campaign skips them |
| Consent | A contact without consent is never queued or sent |
| Late opt-out | An opt-out after queuing stops the message |
| Duplicates | Confirming twice, running two senders or delivering a task twice sends each message once |
| Unclear result | A timeout is marked unknown and is not resent |
| Volume | 10,000 messages finish against the fake server with correct totals |
| Daily limit | Sending stops at 250 people and continues when capacity returns |
| Webhook | Wrong signatures are rejected, and repeated or out-of-order events do not change results |
| Roles | Staff get a 403 on every admin endpoint and cannot see others’ campaigns |
| Import | 10,000 rows load in under 2 minutes, with bad rows listed |
| Queue failure | Stopping RabbitMQ or a sender in the middle of a campaign loses nothing and sends nothing twice |

Automated tests run on every code change: pytest for the backend, Vitest for React components and Playwright for full portal journeys. The volume and import figures are proposed targets.

## Open decisions

1. Must an admin approve each staff campaign? Approval is recommended, because a sent message cannot be recalled.
2. Is 2 marketing messages per customer in 7 days the right limit?
3. Which hosting company and domain will be used for production?
4. Which words should count as STOP in the customers’ languages?
5. How long should customer and message records be kept?
6. Should a later version use Meta’s separate Marketing Messages API? Version 1 uses the standard messages endpoint.
