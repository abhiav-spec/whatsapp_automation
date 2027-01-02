# WhatsApp marketing automation: folder structure

The backend has 17 separate modules and 56 APIs. Every API follows the same layers, so each piece of work has its own file.

## 1. Main choices

| Part | Choice |
| --- | --- |
| Backend | Python with FastAPI |
| ORM | SQLAlchemy 2.0 (async) with the psycopg 3 driver |
| Database changes | Alembic |
| Input and output checks | Pydantic |
| Portals | React, TypeScript and Vite |
| Queue | RabbitMQ |

**Why SQLAlchemy:** it supports what this project depends on, including row locking so a message is sent only once, partial unique indexes, and safe transactions. Alembic is made to work with it, and the database rules in `schema.sql` can be loaded as the first migration.

**File names:** Python cannot normally import a file called `register.controller.py`, so names use an underscore: `register_controller.py`.

## 2. How to build one API

Example: an admin creates a staff account with `POST /users`.

```text
apps/api/src/modules/users/
├── router.py                       # 1. Address, and who may use it
├── validations/
│   └── create_user_validation.py   # 2. Name and email are correct
├── controllers/
│   └── create_user_controller.py   # 3. Read the request, call the service
├── services/
│   └── create_user_service.py      # 4. Rules: email not used, make password
├── repositories/
│   └── create_user_repository.py   # 5. Save with SQLAlchemy
├── dto/
│   └── create_user_dto.py          # 6. Answer without the password hash
├── constants/                      # Fixed values, when needed
├── events/                         # Queue and webhook handlers, when needed
├── jobs/                           # Background tasks, when needed
└── utils/
    └── temporary_password_util.py  # Helper used by the service
```

The request always moves in this order:

```text
Request -> middleware -> router -> validation -> controller -> service -> repository -> PostgreSQL
Answer  <- controller <- dto <- service <- repository
```

Steps for every new API:

1. Add the address to the module's `router.py`, with the role that may use it.
2. Create the validation file for the input.
3. Create the DTO file for the answer.
4. Create the repository file for the database queries.
5. Create the service file for the rules.
6. Create the controller file that connects them.
7. Add a unit test for the service and an integration test for the API.
8. Run `scripts/generate-api-client.sh` so the portals can use it.

### Rules

| Layer | Must do | Must not do |
| --- | --- | --- |
| Router | Set the address and role | Hold any logic |
| Controller | Read the request and return the DTO | Query the database or decide rules |
| Service | Decide the rules and control the transaction | Know about web requests |
| Repository | Run queries with SQLAlchemy | Decide rules |
| Validation | Check the input | Query the database |
| DTO | Choose what is shown | Include passwords, tokens or hashes |

- A module uses another module only through its services, never its repositories.
- Only `shared/whatsapp` calls Meta, and only `shared/queue` uses RabbitMQ.
- Fixed addresses such as `/contacts/export` go above `/contacts/{id}` in the router, or FastAPI reads "export" as an ID.
- Workers call the same services as the API, so rules are written once.
- Every module has its own complete set of folders. Nothing in `auth/dto` is shared with `users/dto`. A folder with no files yet is empty until the module needs it.
- An API that takes no input beyond its address has no validation file, and one that returns a file or nothing has no DTO file.

## 3. Project overview

```text
whatsapp-marketing/
├── apps/
│   ├── api/              # FastAPI backend and workers
│   │   ├── src/
│   │   │   ├── core/     # Starts the application
│   │   │   ├── shared/   # Code used by many modules
│   │   │   ├── modules/  # One folder per feature
│   │   │   └── workers/  # Dispatcher, sender, event processor
│   │   ├── migrations/
│   │   └── tests/
│   ├── admin-portal/     # React portal for admins
│   └── staff-portal/     # React portal for staff
├── packages/             # Code shared by both portals
├── infrastructure/       # Server files
├── scripts/
├── docs/
├── e2e/                  # Browser tests
├── data/                 # Made-up samples
└── .github/              # Automatic tests and release
```

## 4. All APIs

All paths start with `/api/v1`, except the webhook and health check. The API name is the start of each file name.

| Module | API | API name | Who can use it | Purpose |
| --- | --- | --- | --- | --- |
| auth | `POST /auth/login` | `login` | Public | Log in to one portal |
| auth | `POST /auth/otp/setup` | `setup_otp` | Admin, after the password | Connect the authenticator app |
| auth | `POST /auth/otp/confirm` | `confirm_otp` | Admin, after the password | Finish the setup, give recovery codes |
| auth | `POST /auth/otp/verify` | `verify_otp` | Admin, after the password | Check the 6-digit code |
| auth | `POST /auth/refresh` | `refresh_token` | Public, needs its cookie | New tokens for the same login |
| auth | `POST /auth/logout` | `logout` | Public, needs its cookies | End the login |
| auth | `GET /auth/me` | `get_current_user` | Admin, staff | Who is logged in |
| auth | `POST /auth/change-password` | `change_password` | Admin, staff | Change own password |
| users | `POST /users` | `create_user` | Admin | Create a staff account |
| users | `GET /users` | `list_users` | Admin | List staff |
| users | `PATCH /users/{id}` | `update_user` | Admin | Rename, disable or enable |
| users | `POST /users/{id}/reset-password` | `reset_password` | Admin | New temporary password |
| users | `POST /users/{id}/reset-otp` | `reset_otp` | Admin | Remove OTP after a lost phone |
| users | `GET /users/{id}/activity` | `get_user_activity` | Admin | What a staff member did |
| contacts | `POST /contacts` | `create_contact` | Admin, staff | Add one customer |
| contacts | `GET /contacts` | `list_contacts` | Admin, staff | Search and filter |
| contacts | `GET /contacts/{id}` | `get_contact` | Admin, staff | One customer with history |
| contacts | `PATCH /contacts/{id}` | `update_contact` | Admin, staff | Change name or tags |
| contacts | `GET /contacts/export` | `export_contacts` | Admin | Download as CSV |
| contacts | `DELETE /contacts/{id}` | `erase_contact` | Admin | Erase personal data |
| tags | `POST /tags` | `create_tag` | Admin, staff | Create a tag |
| tags | `GET /tags` | `list_tags` | Admin, staff | List tags with counts |
| imports | `POST /contacts/import` | `import_contacts` | Admin, staff | Upload and save customers |
| imports | `GET /imports/{id}` | `get_import` | Admin, staff for own | Totals for one upload |
| imports | `GET /imports/{id}/rejections` | `download_rejections` | Admin, staff for own | Bad rows with reasons |
| consent | `POST /contacts/{id}/consent` | `record_consent` | Admin, staff | Save permission and its source |
| consent | `POST /contacts/{id}/opt-out` | `record_opt_out` | Admin, staff | Stop marketing messages |
| consent | `POST /contacts/{id}/reverse-opt-out` | `reverse_opt_out` | Admin | Restore permission with a reason |
| templates | `GET /templates` | `list_templates` | Admin, staff | Approved templates |
| templates | `POST /templates/sync` | `sync_templates` | Admin | Reload from Meta |
| campaigns | `POST /campaigns` | `create_campaign` | Admin, staff | Save a draft |
| campaigns | `GET /campaigns` | `list_campaigns` | Admin, staff for own | List campaigns |
| campaigns | `GET /campaigns/{id}` | `get_campaign` | Admin, staff for own | One campaign |
| campaigns | `PATCH /campaigns/{id}` | `update_campaign` | Admin, staff for own | Edit a draft |
| campaigns | `GET /campaigns/{id}/preview` | `preview_campaign` | Admin, staff for own | Eligible count, sample and cost |
| campaigns | `POST /campaigns/{id}/test` | `test_campaign` | Admin, staff for own | Send one test message |
| campaigns | `POST /campaigns/{id}/confirm` | `confirm_campaign` | Admin, staff for own | Send now, schedule or ask approval |
| campaigns | `POST /campaigns/{id}/approve` | `approve_campaign` | Admin | Approve a campaign |
| campaigns | `POST /campaigns/{id}/pause` | `pause_campaign` | Admin, staff for own | Pause sending |
| campaigns | `POST /campaigns/{id}/resume` | `resume_campaign` | Admin, staff for own | Continue sending |
| campaigns | `POST /campaigns/{id}/cancel` | `cancel_campaign` | Admin, staff for own | Stop for good |
| webhooks | `GET /webhooks/whatsapp` | `verify_webhook` | Meta only | Setup check |
| webhooks | `POST /webhooks/whatsapp` | `receive_webhook` | Meta only | Check signature and save |
| auto_replies | `POST /auto-replies` | `create_rule` | Admin | Add a reply |
| auto_replies | `GET /auto-replies` | `list_rules` | Admin | List replies |
| auto_replies | `PATCH /auto-replies/{id}` | `update_rule` | Admin | Edit text, keywords or on/off |
| follow_ups | `GET /follow-ups` | `list_follow_ups` | Admin, staff for own | Open and closed follow-ups |
| follow_ups | `POST /follow-ups/{id}/close` | `close_follow_up` | Admin, staff for own | Close with a note |
| reports | `GET /dashboard` | `get_dashboard` | Admin, staff for own | Totals and recent campaigns |
| reports | `GET /campaigns/{id}/report` | `get_campaign_report` | Admin, staff for own | Results of one campaign |
| reports | `GET /campaigns/{id}/report/export` | `export_campaign_report` | Admin, staff for own | Results as CSV |
| alerts | `GET /alerts` | `list_alerts` | Admin | Open problems |
| alerts | `POST /alerts/{id}/resolve` | `resolve_alert` | Admin | Mark as solved |
| whatsapp_account | `GET /settings/whatsapp` | `get_account_status` | Admin | Never shows the token |
| whatsapp_account | `POST /settings/whatsapp/resume` | `resume_sending` | Admin | Start again after an emergency stop |
| health | `GET /health` | `check_health` | Monitoring | API, database and queue |

## 5. Complete folder structure

```text
whatsapp-marketing/
├── apps/                                                       # Everything that runs
│   ├── api/                                                    # FastAPI backend and background workers
│   │   ├── src/
│   │   │   ├── core/                                           # Starts the application
│   │   │   │   ├── bootstrap.py                                # Open the database, close it at the end
│   │   │   │   ├── server.py                                   # Middleware, routes and error handling
│   │   │   │   ├── router.py                                   # Joins every module's router
│   │   │   │   ├── admin_commands.py                           # First admin, password and OTP reset
│   │   │   │   ├── example_replies.py                          # Example automatic replies, for testing
│   │   │   │   └── cli.py                                      # Terminal commands
│   │   │   ├── shared/                                         # Code used by many modules
│   │   │   │   ├── config/
│   │   │   │   │   └── settings.py                             # Reads and checks environment settings
│   │   │   │   ├── database/
│   │   │   │   │   ├── engine.py                               # Connection pool
│   │   │   │   │   ├── session.py                              # One session per request or task
│   │   │   │   │   ├── health.py                               # Database check
│   │   │   │   │   ├── errors.py                               # Which database rule refused a change
│   │   │   │   │   └── models/                                 # SQLAlchemy models, all 24 tables
│   │   │   │   │       ├── all_models.py                       # Loads every table
│   │   │   │   │       ├── base.py                             # ID and time columns
│   │   │   │   │       ├── user.py                             # users, sessions, tokens, OTP
│   │   │   │   │       ├── contact.py                          # contacts, tags, contact_tags, suppressed_phones
│   │   │   │   │       ├── import_file.py                      # imports, import_rejections
│   │   │   │   │       ├── consent.py                          # consent_events
│   │   │   │   │       ├── template.py                         # templates
│   │   │   │   │       ├── campaign.py                         # campaigns
│   │   │   │   │       ├── message.py                          # messages
│   │   │   │   │       ├── webhook_event.py                    # webhook_events
│   │   │   │   │       ├── inbound_message.py                  # inbound_messages
│   │   │   │   │       ├── auto_reply.py                       # auto_reply_rules, auto_reply_keywords
│   │   │   │   │       ├── follow_up.py                        # follow_ups
│   │   │   │   │       ├── alert.py                            # alerts
│   │   │   │   │       ├── audit_log.py                        # audit_logs
│   │   │   │   │       └── whatsapp_account.py                 # whatsapp_account
│   │   │   │   ├── queue/                                      # The only code that talks to RabbitMQ
│   │   │   │   │   ├── connection.py                           # Connect, and publish with confirmation
│   │   │   │   │   ├── topology.py                             # Queue names and settings
│   │   │   │   │   └── consumer.py                             # Acknowledge, retry, failed queue
│   │   │   │   ├── whatsapp/                                   # The only code that talks to Meta
│   │   │   │   │   ├── client.py                               # Calls the Cloud API
│   │   │   │   │   ├── payload_builder.py                      # Build messages
│   │   │   │   │   ├── payload_reader.py                       # Read webhooks
│   │   │   │   │   ├── signature.py                            # Check a webhook is from Meta
│   │   │   │   │   └── error_codes.py                          # Retry, fail or pause
│   │   │   │   ├── logger/
│   │   │   │   │   └── logger.py                               # Logs with phone numbers hidden
│   │   │   │   ├── middleware/
│   │   │   │   │   ├── portal.py                               # Which portal sent this?
│   │   │   │   │   ├── authenticate.py                         # Is the user logged in?
│   │   │   │   │   ├── require_role.py                         # Admin or staff?
│   │   │   │   │   ├── csrf.py
│   │   │   │   │   ├── rate_limit.py
│   │   │   │   │   ├── request_id.py                           # Follow one request in the logs
│   │   │   │   │   └── error_handler.py                        # One error format
│   │   │   │   ├── errors/
│   │   │   │   │   └── app_errors.py                           # NotFound, NotAllowed, RuleBroken
│   │   │   │   ├── dto/
│   │   │   │   │   ├── error_dto.py
│   │   │   │   │   └── page_dto.py                             # Lists with pages
│   │   │   │   ├── constants/
│   │   │   │   │   ├── consent.py                              # none, granted, opted_out
│   │   │   │   │   ├── cookies.py                              # Cookie names
│   │   │   │   │   └── roles.py                                # admin, staff
│   │   │   │   └── utils/
│   │   │   │       ├── simple_text_util.py                     # Compare what people write
│   │   │   │       ├── stop_word_util.py                       # STOP in English and Hindi
│   │   │   │       ├── text_types.py                           # Name, email and search text, checked
│   │   │   │       ├── token_util.py                           # Random tokens and their hashes
│   │   │   │       ├── access_token_util.py                    # Create and read access tokens
│   │   │   │       ├── csrf_util.py                            # CSRF token
│   │   │   │       ├── phone_util.py                           # Clean numbers to 91XXXXXXXXXX
│   │   │   │       ├── time_util.py                            # UTC to Indian time
│   │   │   │       ├── csv_util.py                             # Safe CSV files
│   │   │   │       └── pagination_util.py
│   │   │   ├── modules/                                        # One folder per feature
│   │   │   │   ├── auth/                                       # Login, OTP, tokens and own password
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── change_password_controller.py       # POST /auth/change-password
│   │   │   │   │   │   ├── confirm_otp_controller.py           # POST /auth/otp/confirm
│   │   │   │   │   │   ├── get_current_user_controller.py      # GET /auth/me
│   │   │   │   │   │   ├── login_controller.py                 # POST /auth/login
│   │   │   │   │   │   ├── logout_controller.py                # POST /auth/logout
│   │   │   │   │   │   ├── refresh_token_controller.py         # POST /auth/refresh
│   │   │   │   │   │   ├── request_parts.py                    # Small pieces the controllers share
│   │   │   │   │   │   ├── setup_otp_controller.py             # POST /auth/otp/setup
│   │   │   │   │   │   └── verify_otp_controller.py            # POST /auth/otp/verify
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── change_password_service.py
│   │   │   │   │   │   ├── complete_login_service.py           # Start a session and create its tokens
│   │   │   │   │   │   ├── confirm_otp_service.py
│   │   │   │   │   │   ├── get_current_user_service.py
│   │   │   │   │   │   ├── lock_account_service.py             # Count wrong tries, lock after 5
│   │   │   │   │   │   ├── login_service.py
│   │   │   │   │   │   ├── logout_service.py
│   │   │   │   │   │   ├── otp_challenge_service.py            # Rules shared by the three OTP steps
│   │   │   │   │   │   ├── refresh_token_service.py            # Swap tokens, stop a copied one
│   │   │   │   │   │   ├── setup_otp_service.py
│   │   │   │   │   │   └── verify_otp_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── change_password_repository.py
│   │   │   │   │   │   ├── login_repository.py
│   │   │   │   │   │   ├── logout_repository.py
│   │   │   │   │   │   ├── otp_repository.py
│   │   │   │   │   │   └── refresh_token_repository.py
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   ├── change_password_validation.py
│   │   │   │   │   │   ├── login_validation.py
│   │   │   │   │   │   └── otp_validation.py                   # Used by confirm and verify
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   ├── confirm_otp_dto.py
│   │   │   │   │   │   ├── get_current_user_dto.py
│   │   │   │   │   │   ├── login_dto.py
│   │   │   │   │   │   └── setup_otp_dto.py
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── session_constants.py                # Login times, lock and password limits
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   │       ├── otp_util.py                         # 6-digit codes and recovery codes
│   │   │   │   │       ├── password_util.py                    # Argon2id hash and check
│   │   │   │   │       └── session_util.py                     # Create and clear the login cookies
│   │   │   │   ├── users/                                      # Staff accounts, managed by admins
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── create_user_controller.py           # POST /users
│   │   │   │   │   │   ├── get_user_activity_controller.py     # GET /users/{id}/activity
│   │   │   │   │   │   ├── list_users_controller.py            # GET /users
│   │   │   │   │   │   ├── reset_otp_controller.py             # POST /users/{id}/reset-otp
│   │   │   │   │   │   ├── reset_password_controller.py        # POST /users/{id}/reset-password
│   │   │   │   │   │   └── update_user_controller.py           # PATCH /users/{id}
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── change_account_service.py           # Checks shared by every change
│   │   │   │   │   │   ├── create_user_service.py
│   │   │   │   │   │   ├── get_user_activity_service.py
│   │   │   │   │   │   ├── is_active_user_service.py           # Used by other modules
│   │   │   │   │   │   ├── list_users_service.py
│   │   │   │   │   │   ├── reset_otp_service.py
│   │   │   │   │   │   ├── reset_password_service.py
│   │   │   │   │   │   └── update_user_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── create_user_repository.py
│   │   │   │   │   │   ├── find_user_repository.py             # Find and lock accounts by ID
│   │   │   │   │   │   └── list_users_repository.py
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   ├── create_user_validation.py
│   │   │   │   │   │   ├── get_user_activity_validation.py
│   │   │   │   │   │   ├── list_users_validation.py
│   │   │   │   │   │   └── update_user_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   ├── create_user_dto.py
│   │   │   │   │   │   ├── get_user_activity_dto.py
│   │   │   │   │   │   ├── reset_password_dto.py
│   │   │   │   │   │   └── user_dto.py                         # One account, without the password hash
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   │       └── temporary_password_util.py          # Make a random first password
│   │   │   │   ├── contacts/                                   # Customer records
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── create_contact_controller.py        # POST /contacts
│   │   │   │   │   │   ├── erase_contact_controller.py         # DELETE /contacts/{id}
│   │   │   │   │   │   ├── export_contacts_controller.py       # GET /contacts/export
│   │   │   │   │   │   ├── get_contact_controller.py           # GET /contacts/{id}
│   │   │   │   │   │   ├── list_contacts_controller.py         # GET /contacts
│   │   │   │   │   │   └── update_contact_controller.py        # PATCH /contacts/{id}
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── audience_service.py                 # Used by the campaigns module
│   │   │   │   │   │   ├── create_contact_service.py
│   │   │   │   │   │   ├── erase_contact_service.py
│   │   │   │   │   │   ├── export_contacts_service.py
│   │   │   │   │   │   ├── get_contact_service.py
│   │   │   │   │   │   ├── list_contacts_service.py
│   │   │   │   │   │   ├── lock_contact_service.py             # Used by the consent module too
│   │   │   │   │   │   ├── save_many_contacts_service.py       # Used by the imports module
│   │   │   │   │   │   ├── update_contact_service.py
│   │   │   │   │   │   └── whatsapp_person_service.py          # Who wrote this?
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── audience_repository.py              # Customers of a campaign
│   │   │   │   │   │   ├── contact_tags_repository.py          # Tags of customers
│   │   │   │   │   │   ├── create_contact_repository.py
│   │   │   │   │   │   ├── erase_contact_repository.py
│   │   │   │   │   │   ├── get_contact_repository.py           # Find or lock one customer
│   │   │   │   │   │   ├── list_contacts_repository.py
│   │   │   │   │   │   ├── save_many_contacts_repository.py    # Thousands of customers, a few queries
│   │   │   │   │   │   └── whatsapp_person_repository.py       # Meta's user ID
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   ├── contact_filters.py                  # Shared by the list and the export
│   │   │   │   │   │   ├── create_contact_validation.py
│   │   │   │   │   │   ├── list_contacts_validation.py
│   │   │   │   │   │   └── update_contact_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   ├── contact_dto.py                      # One customer in a list
│   │   │   │   │   │   └── get_contact_dto.py
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   │       └── phone_hash_util.py                  # Recognise an erased number again
│   │   │   │   ├── tags/                                       # Customer groups
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── create_tag_controller.py            # POST /tags
│   │   │   │   │   │   └── list_tags_controller.py             # GET /tags
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── check_tags_service.py               # Used by other modules
│   │   │   │   │   │   ├── create_tag_service.py
│   │   │   │   │   │   ├── get_or_create_tags_service.py       # Used by the imports module
│   │   │   │   │   │   └── list_tags_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── create_tag_repository.py
│   │   │   │   │   │   └── list_tags_repository.py
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   └── create_tag_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   └── tag_dto.py                          # One tag and its number of customers
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   ├── imports/                                    # Excel and CSV upload
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── download_rejections_controller.py   # GET /imports/{id}/rejections
│   │   │   │   │   │   ├── get_import_controller.py            # GET /imports/{id}
│   │   │   │   │   │   └── import_contacts_controller.py       # POST /contacts/import
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── download_rejections_service.py
│   │   │   │   │   │   ├── forget_rejected_rows_service.py     # Used when a customer is erased
│   │   │   │   │   │   ├── get_import_service.py
│   │   │   │   │   │   ├── process_import_service.py           # Save the rows, in the background
│   │   │   │   │   │   └── start_import_service.py             # Check the file and accept it
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── imports_repository.py               # One row per uploaded file
│   │   │   │   │   │   └── rejections_repository.py            # Bad rows with their reason
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   └── uploaded_file.py                    # Take the file from the request, check its size
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   └── import_dto.py                       # Status and totals
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── import_constants.py                 # File types, 10 MB limit, column names
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   │       ├── file_reader_util.py                 # Read .xlsx and .csv safely
│   │   │   │   │       └── row_check_util.py                   # Check each row
│   │   │   │   ├── consent/                                    # Permission and opt-out
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── record_consent_controller.py        # POST /contacts/{id}/consent
│   │   │   │   │   │   ├── record_opt_out_controller.py        # POST /contacts/{id}/opt-out
│   │   │   │   │   │   └── reverse_opt_out_controller.py       # POST /contacts/{id}/reverse-opt-out
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── add_consent_event_service.py        # Save the event and the audit log
│   │   │   │   │   │   ├── list_consent_history_service.py     # Used by the contacts module
│   │   │   │   │   │   ├── record_consent_service.py
│   │   │   │   │   │   ├── record_opt_out_service.py
│   │   │   │   │   │   ├── record_whatsapp_opt_out_service.py  # Used by the messages module
│   │   │   │   │   │   ├── reverse_opt_out_service.py
│   │   │   │   │   │   └── save_file_consents_service.py       # Used by the imports module
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── add_consent_event_repository.py     # Add one event
│   │   │   │   │   │   └── list_consent_events_repository.py   # Consent history
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   ├── consent_event_input.py              # Fields shared by the three APIs
│   │   │   │   │   │   ├── record_consent_validation.py
│   │   │   │   │   │   ├── record_opt_out_validation.py
│   │   │   │   │   │   └── reverse_opt_out_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   └── consent_dto.py                      # The new consent status
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── consent_sources.py                  # billing_form, website, phone_call...
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   ├── templates/                                  # Messages approved by Meta
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── list_templates_controller.py        # GET /templates
│   │   │   │   │   │   └── sync_templates_controller.py        # POST /templates/sync
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── get_template_service.py             # Used by the campaigns module
│   │   │   │   │   │   ├── list_templates_service.py
│   │   │   │   │   │   └── sync_templates_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── get_template_repository.py
│   │   │   │   │   │   ├── list_templates_repository.py
│   │   │   │   │   │   └── sync_templates_repository.py
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   └── list_templates_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   ├── list_templates_dto.py
│   │   │   │   │   │   └── sync_templates_dto.py
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── template_constants.py               # Statuses, reasons and times
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   │   └── sync_templates_job.py               # Reload every day
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   │       ├── template_parts_util.py              # Can a campaign use it?
│   │   │   │   │       └── template_variables_util.py          # Find {{1}}, {{2}} in the text
│   │   │   │   ├── campaigns/                                  # Create, approve and control campaigns
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── approve_campaign_controller.py      # POST /campaigns/{id}/approve
│   │   │   │   │   │   ├── cancel_campaign_controller.py       # POST /campaigns/{id}/cancel
│   │   │   │   │   │   ├── confirm_campaign_controller.py      # POST /campaigns/{id}/confirm
│   │   │   │   │   │   ├── create_campaign_controller.py       # POST /campaigns
│   │   │   │   │   │   ├── get_campaign_controller.py          # GET /campaigns/{id}
│   │   │   │   │   │   ├── list_campaigns_controller.py        # GET /campaigns
│   │   │   │   │   │   ├── pause_campaign_controller.py        # POST /campaigns/{id}/pause
│   │   │   │   │   │   ├── preview_campaign_controller.py      # GET /campaigns/{id}/preview
│   │   │   │   │   │   ├── resume_campaign_controller.py       # POST /campaigns/{id}/resume
│   │   │   │   │   │   ├── test_campaign_controller.py         # POST /campaigns/{id}/test
│   │   │   │   │   │   └── update_campaign_controller.py       # PATCH /campaigns/{id}
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── approve_campaign_service.py
│   │   │   │   │   │   ├── campaign_log_service.py             # Who did what
│   │   │   │   │   │   ├── cancel_campaign_service.py
│   │   │   │   │   │   ├── check_campaign_service.py           # Can the template be used?
│   │   │   │   │   │   ├── confirm_campaign_service.py
│   │   │   │   │   │   ├── create_campaign_service.py
│   │   │   │   │   │   ├── find_campaign_service.py            # Staff see only their own
│   │   │   │   │   │   ├── get_campaign_service.py
│   │   │   │   │   │   ├── list_campaigns_service.py
│   │   │   │   │   │   ├── pause_campaign_service.py
│   │   │   │   │   │   ├── preview_campaign_service.py
│   │   │   │   │   │   ├── resume_campaign_service.py
│   │   │   │   │   │   ├── sending_campaign_service.py         # Used by the messages module
│   │   │   │   │   │   ├── start_campaign_service.py           # Now, or wait for its time
│   │   │   │   │   │   ├── test_campaign_service.py
│   │   │   │   │   │   └── update_campaign_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   └── campaigns_repository.py             # Read and lock campaigns
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   ├── campaign_input.py                   # Variables and audience
│   │   │   │   │   │   ├── confirm_campaign_validation.py
│   │   │   │   │   │   ├── create_campaign_validation.py
│   │   │   │   │   │   ├── list_campaigns_validation.py
│   │   │   │   │   │   ├── test_campaign_validation.py
│   │   │   │   │   │   └── update_campaign_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   ├── campaign_dto.py                     # One campaign
│   │   │   │   │   │   ├── get_campaign_dto.py
│   │   │   │   │   │   ├── list_campaigns_dto.py
│   │   │   │   │   │   └── preview_campaign_dto.py
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── campaign_constants.py               # Limits and times
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   │   ├── complete_campaigns_job.py           # Mark finished campaigns
│   │   │   │   │   │   └── start_scheduled_campaigns_job.py    # Start campaigns when their time comes
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   │       ├── audience_util.py                    # Tags to customer list
│   │   │   │   │       ├── cost_util.py                        # Rupees with GST
│   │   │   │   │       └── message_values_util.py              # Values for one customer
│   │   │   │   ├── messages/                                   # Sending queue (no API, used by workers)
│   │   │   │   │   ├── router.py
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── check_message_service.py            # Every rule, just before sending
│   │   │   │   │   │   ├── daily_limit_service.py              # Meta's 24-hour limit
│   │   │   │   │   │   ├── message_facts_service.py            # Used by the webhooks module
│   │   │   │   │   │   ├── queue_messages_service.py           # Used by the campaigns module
│   │   │   │   │   │   ├── save_result_service.py              # What Meta's answer means
│   │   │   │   │   │   ├── send_message_service.py             # Check the rules, then send once
│   │   │   │   │   │   ├── update_status_service.py            # Move a status forward only
│   │   │   │   │   │   └── weekly_limit_service.py             # Limit per customer in 7 days
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   └── message_repository.py               # Lock, update and count messages
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── message_constants.py                # Speed and waiting times
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   │   └── message_task_handler.py             # Consumer: handles one send task
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   │   ├── mark_stuck_messages_job.py          # Unclear results become unknown
│   │   │   │   │   │   ├── publish_messages_job.py             # Producer: queued rows to RabbitMQ
│   │   │   │   │   │   ├── report_failed_tasks_job.py          # Alert for the admin
│   │   │   │   │   │   └── report_unknown_messages_job.py      # Alert after 24 hours
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   ├── webhooks/                                   # Events from Meta
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── receive_webhook_controller.py       # POST /webhooks/whatsapp
│   │   │   │   │   │   └── verify_webhook_controller.py        # GET /webhooks/whatsapp
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── receive_webhook_service.py
│   │   │   │   │   │   ├── stop_person_service.py              # A STOP, also from unknown people
│   │   │   │   │   │   └── verify_webhook_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── inbound_message_repository.py       # Save what a customer wrote
│   │   │   │   │   │   └── receive_webhook_repository.py
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   └── verify_webhook_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── webhook_constants.py                # Limits and times
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   │   ├── incoming_message_handler.py         # Customer replies
│   │   │   │   │   │   ├── message_status_handler.py           # Delivered, read, failed
│   │   │   │   │   │   ├── outcome.py                          # What a handler found out
│   │   │   │   │   │   ├── user_preference_handler.py          # Stop or resume inside WhatsApp
│   │   │   │   │   │   └── webhook_task_handler.py             # Consumer: picks the right handler
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   │   ├── delete_old_events_job.py            # Remove raw events after 30 days
│   │   │   │   │   │   ├── publish_events_job.py               # Producer: saved events to RabbitMQ
│   │   │   │   │   │   └── report_silence_job.py               # Alert when Meta says nothing
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   │       ├── clean_json_util.py                  # What PostgreSQL refuses
│   │   │   │   │       └── event_key_util.py                   # Spot repeated events
│   │   │   │   ├── auto_replies/                               # Keyword replies, edited by admins
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── create_rule_controller.py           # POST /auto-replies
│   │   │   │   │   │   ├── list_rules_controller.py            # GET /auto-replies
│   │   │   │   │   │   └── update_rule_controller.py           # PATCH /auto-replies/{id}
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── check_rule_service.py               # Rules for every reply, new or changed
│   │   │   │   │   │   ├── create_rule_service.py
│   │   │   │   │   │   ├── list_rules_service.py
│   │   │   │   │   │   ├── match_keyword_service.py            # What does the customer want?
│   │   │   │   │   │   ├── reply_to_customer_service.py        # STOP, follow-up, person, keyword, menu
│   │   │   │   │   │   ├── save_reply_result_service.py        # Save the answer and later news from Meta
│   │   │   │   │   │   ├── send_reply_service.py               # Send, and try again when that is safe
│   │   │   │   │   │   └── update_rule_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── replies_repository.py               # Replies saved with the customer's message
│   │   │   │   │   │   └── rules_repository.py                 # Rules and their keywords
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   ├── create_rule_validation.py
│   │   │   │   │   │   ├── rule_input.py                       # Shared by create and update
│   │   │   │   │   │   └── update_rule_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   └── rule_dto.py                         # One automatic reply
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── auto_reply_constants.py             # Limits, times and lists of words
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   │   └── mark_stuck_replies_job.py           # Unclear results become unknown
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   ├── follow_ups/                                 # Customers who need a person
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── close_follow_up_controller.py       # POST /follow-ups/{id}/close
│   │   │   │   │   │   └── list_follow_ups_controller.py       # GET /follow-ups
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── close_follow_up_service.py
│   │   │   │   │   │   ├── list_follow_ups_service.py
│   │   │   │   │   │   └── open_follow_up_service.py           # Used by automatic replies
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── close_follow_up_repository.py
│   │   │   │   │   │   ├── list_follow_ups_repository.py
│   │   │   │   │   │   └── open_follow_up_repository.py        # One open follow-up for each customer
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   ├── close_follow_up_validation.py
│   │   │   │   │   │   └── list_follow_ups_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   └── list_follow_ups_dto.py
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   ├── follow_up_constants.py              # Limits
│   │   │   │   │   │   └── follow_up_reasons.py                # Why a customer needs a person
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   ├── reports/                                    # Dashboard and results
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── export_campaign_report_controller.py
│   │   │   │   │   │   ├── get_campaign_report_controller.py   # GET /campaigns/{id}/report
│   │   │   │   │   │   └── get_dashboard_controller.py         # GET /dashboard
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── export_campaign_report_service.py   # CSV file
│   │   │   │   │   │   ├── get_campaign_report_service.py
│   │   │   │   │   │   └── get_dashboard_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── get_campaign_report_repository.py
│   │   │   │   │   │   └── get_dashboard_repository.py
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   └── get_dashboard_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   ├── get_campaign_report_dto.py
│   │   │   │   │   │   ├── get_dashboard_dto.py
│   │   │   │   │   │   └── totals_dto.py                       # Messages, counted for people
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── report_constants.py                 # Times, and Meta's errors in simple words
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   │       ├── error_text_util.py                  # Why a message failed, for people
│   │   │   │   │       └── totals_util.py                      # Add up the statuses
│   │   │   │   ├── alerts/                                     # Problems for admins
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── list_alerts_controller.py           # GET /alerts
│   │   │   │   │   │   └── resolve_alert_controller.py         # POST /alerts/{id}/resolve
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── clear_alerts_service.py             # Used by other modules
│   │   │   │   │   │   ├── list_alerts_service.py
│   │   │   │   │   │   ├── raise_alert_service.py              # Used by workers
│   │   │   │   │   │   └── resolve_alert_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── clear_alerts_repository.py
│   │   │   │   │   │   ├── list_alerts_repository.py
│   │   │   │   │   │   ├── raise_alert_repository.py
│   │   │   │   │   │   └── resolve_alert_repository.py
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   │   └── list_alerts_validation.py
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   └── list_alerts_dto.py                  # One problem
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   ├── audit_logs/                                 # Who did what (no API, used by all modules)
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   └── write_audit_log_service.py          # Save one action
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   └── audit_log_repository.py             # Add only, never edit
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── audit_actions.py                    # user.create, campaign.confirm...
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   ├── whatsapp_account/                           # Connection, quality and daily limit
│   │   │   │   │   ├── router.py                               # Addresses of this module
│   │   │   │   │   ├── controllers/                            # Read the request, return the answer
│   │   │   │   │   │   ├── get_account_status_controller.py    # GET /settings/whatsapp
│   │   │   │   │   │   └── resume_sending_controller.py        # POST /settings/whatsapp/resume
│   │   │   │   │   ├── services/                               # Business rules
│   │   │   │   │   │   ├── emergency_pause_service.py          # Stop all sending after a serious error
│   │   │   │   │   │   ├── get_account_status_service.py
│   │   │   │   │   │   ├── get_daily_limit_service.py          # Used by the campaigns module
│   │   │   │   │   │   ├── refresh_account_service.py          # Ask Meta and save the answer
│   │   │   │   │   │   └── resume_sending_service.py
│   │   │   │   │   ├── repositories/                           # Database queries
│   │   │   │   │   │   ├── get_account_status_repository.py
│   │   │   │   │   │   └── lock_account_repository.py          # One change at a time
│   │   │   │   │   ├── validations/                            # Check the input (Pydantic)
│   │   │   │   │   ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │   │   │   └── get_account_status_dto.py
│   │   │   │   │   ├── constants/                              # Fixed values
│   │   │   │   │   │   └── account_constants.py                # Times and alert texts
│   │   │   │   │   ├── events/                                 # Queue and webhook handlers
│   │   │   │   │   ├── jobs/                                   # Background tasks
│   │   │   │   │   │   └── refresh_account_job.py              # Read the limit from Meta every hour
│   │   │   │   │   └── utils/                                  # Small helpers
│   │   │   │   └── health/                                     # Service check
│   │   │   │       ├── router.py                               # Addresses of this module
│   │   │   │       ├── controllers/                            # Read the request, return the answer
│   │   │   │       │   └── check_health_controller.py          # GET /health
│   │   │   │       ├── services/                               # Business rules
│   │   │   │       │   └── check_health_service.py
│   │   │   │       ├── repositories/                           # Database queries
│   │   │   │       ├── validations/                            # Check the input (Pydantic)
│   │   │   │       ├── dto/                                    # Shape of the answer (Pydantic)
│   │   │   │       │   └── check_health_dto.py
│   │   │   │       ├── constants/                              # Fixed values
│   │   │   │       ├── events/                                 # Queue and webhook handlers
│   │   │   │       ├── jobs/                                   # Background tasks
│   │   │   │       └── utils/                                  # Small helpers
│   │   │   └── workers/                                        # One process each; they only call modules
│   │   │       ├── dispatcher.py                               # Producer: runs the jobs
│   │   │       ├── sender.py                                   # Consumer: campaign messages
│   │   │       └── event_processor.py                          # Consumer: statuses, replies and our answers
│   │   ├── migrations/                                         # Database changes (Alembic)
│   │   │   ├── env.py
│   │   │   └── versions/                                       # One file per change
│   │   │       ├── 0001_initial_schema.sql
│   │   │       ├── 0001_initial_schema.py                      # The 24 tables and their rules
│   │   │       ├── 0002_whatsapp_account_status.sql
│   │   │       └── 0002_whatsapp_account_status.py             # Last check and pause time
│   │   ├── tests/
│   │   │   ├── conftest.py                                     # Starts the API and the test database
│   │   │   ├── factories.py                                    # Made-up users and a test browser
│   │   │   ├── unit/                                           # No database needed
│   │   │   │   ├── modules/auth/                               # OTP, passwords and cookies
│   │   │   │   ├── modules/users/                              # Temporary password
│   │   │   │   └── shared/                                     # Access token, CSRF, limits and settings, phones, CSV
│   │   │   ├── integration/                                    # The real API with a real database
│   │   │   │   ├── modules/auth/                               # Login, OTP, tokens, sessions, roles, passwords
│   │   │   │   ├── modules/health/
│   │   │   │   ├── modules/contacts/                           # Create, find, change, export, erase
│   │   │   │   ├── modules/consent/                            # Agree, STOP, undo a STOP
│   │   │   │   ├── modules/imports/                            # Uploads, bad rows, faults halfway
│   │   │   │   ├── modules/tags/                               # Create and list
│   │   │   │   ├── modules/users/                              # Who may use it, create, list, change, activity
│   │   │   │   ├── modules/campaigns/                          # Drafts, confirm, control, jobs
│   │   │   │   ├── modules/messages/                           # Sending, retries, limits and the queue
│   │   │   │   ├── modules/webhooks/                           # Signed news, statuses, replies and STOP
│   │   │   │   ├── modules/auto_replies/                       # Keywords, menu, limits, faults while sending
│   │   │   │   ├── modules/follow_ups/                         # List, close, only the own ones
│   │   │   │   ├── modules/reports/                            # Every number, and who may see it
│   │   │   │   ├── modules/alerts/                             # List, resolve, not while paused
│   │   │   │   ├── modules/templates/                          # Copy from Meta, list
│   │   │   │   ├── modules/whatsapp_account/                   # Check, emergency stop, start again
│   │   │   │   └── test_database.py                            # Migration and schema document match
│   │   │   └── fake_meta/                                      # Pretend WhatsApp server
│   │   │       └── server.py
│   │   ├── pyproject.toml                                      # Packages and tool settings
│   │   ├── uv.lock                                             # Exact versions
│   │   ├── alembic.ini
│   │   ├── .env.example                                        # Setting names only
│   │   └── Dockerfile                                          # One image for the API and workers
│   ├── admin-portal/                                           # React portal for admins
│   │   ├── public/
│   │   │   └── logo.svg
│   │   ├── src/
│   │   │   ├── app/
│   │   │   │   ├── menu.tsx                                    # Pages in the menu
│   │   │   │   └── router.tsx                                  # Page addresses
│   │   │   ├── pages/
│   │   │   │   ├── AlertsPage.tsx
│   │   │   │   ├── ApprovalsPage.tsx
│   │   │   │   ├── AutoRepliesPage.tsx
│   │   │   │   ├── EnterCodePage.tsx                           # 6-digit code or recovery code
│   │   │   │   ├── LoginPage.tsx
│   │   │   │   ├── RecoveryCodes.tsx                           # Shown once
│   │   │   │   ├── SetUpCodePage.tsx                           # QR code at the first login
│   │   │   │   ├── StaffActivityPage.tsx
│   │   │   │   ├── StaffPage.tsx                               # Create and disable accounts
│   │   │   │   └── WhatsappSettingsPage.tsx
│   │   │   ├── index.css
│   │   │   ├── login.test.tsx
│   │   │   ├── main.tsx                                        # Starts the portal
│   │   │   └── pages.test.tsx
│   │   ├── index.html
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   └── vite.config.ts
│   └── staff-portal/                                           # React portal for staff
│       ├── public/
│       │   └── logo.svg
│       ├── src/
│       │   ├── app/
│       │   │   ├── menu.tsx                                    # Pages in the menu
│       │   │   └── router.tsx                                  # Page addresses
│       │   ├── pages/
│       │   │   └── LoginPage.tsx
│       │   ├── index.css
│       │   ├── main.tsx                                        # Starts the portal
│       │   └── staff.test.tsx                                  # What is different for staff
│       ├── index.html
│       ├── package.json
│       ├── tsconfig.json
│       └── vite.config.ts
├── packages/                                                   # Code shared by both portals
│   ├── ui/                                                     # Buttons, tables and forms
│   │   ├── src/
│   │   │   ├── components/
│   │   │   │   ├── Button.tsx
│   │   │   │   ├── Card.tsx
│   │   │   │   ├── Choice.tsx                                  # Radio button or box to tick
│   │   │   │   ├── Dialog.tsx                                  # Window with a question or form
│   │   │   │   ├── EmptyState.tsx
│   │   │   │   ├── ErrorMessage.tsx
│   │   │   │   ├── Facts.tsx                                   # Names with values, big numbers
│   │   │   │   ├── Field.tsx                                   # Label, hint and error of a field
│   │   │   │   ├── Input.tsx
│   │   │   │   ├── Loading.tsx
│   │   │   │   ├── Logo.tsx
│   │   │   │   ├── PageHeader.tsx
│   │   │   │   ├── Pagination.tsx
│   │   │   │   ├── Select.tsx
│   │   │   │   ├── StatusBadge.tsx
│   │   │   │   ├── Table.tsx
│   │   │   │   └── TextArea.tsx
│   │   │   ├── format.ts                                       # Numbers, money, dates, phone numbers
│   │   │   ├── index.ts
│   │   │   └── theme.css                                       # Colors and fonts
│   │   └── package.json
│   ├── api-client/                                             # Generated from the backend, never edited by hand
│   │   ├── src/
│   │   │   ├── generated/
│   │   │   │   └── schema.d.ts                                 # Made by scripts/generate-api-client.sh
│   │   │   ├── client.test.ts
│   │   │   ├── client.ts                                       # Cookies, CSRF, errors, files
│   │   │   └── index.ts
│   │   └── package.json
│   └── features/                                               # Screens used by both portals
│       ├── src/
│       │   ├── auth/
│       │   │   ├── AuthLayout.tsx                              # Look of all login pages
│       │   │   ├── ChangePasswordForm.tsx
│       │   │   ├── CodeInput.tsx
│       │   │   ├── LoginForm.tsx
│       │   │   ├── ProtectedRoute.tsx
│       │   │   └── useCurrentUser.ts
│       │   ├── campaigns/
│       │   │   ├── AudiencePicker.tsx
│       │   │   ├── CampaignDialogs.tsx                         # Confirm, test, pause, cancel, approve
│       │   │   ├── CampaignForm.tsx                            # Write and send a draft
│       │   │   ├── CampaignStatusBadge.tsx
│       │   │   ├── MessagePreview.tsx
│       │   │   ├── VariableFields.tsx                          # Fill the gaps of a template
│       │   │   ├── campaignTexts.ts                            # Reasons in simple words
│       │   │   └── useCampaigns.ts
│       │   ├── contacts/
│       │   │   ├── ConsentBadge.tsx
│       │   │   ├── ConsentDialog.tsx
│       │   │   ├── ConsentHistory.tsx
│       │   │   ├── ContactForm.tsx
│       │   │   ├── TagPicker.tsx
│       │   │   └── useContacts.ts
│       │   ├── follow-ups/
│       │   │   ├── FollowUpDetails.tsx
│       │   │   ├── FollowUpList.tsx
│       │   │   └── useFollowUps.ts
│       │   ├── imports/
│       │   │   ├── FileUpload.tsx
│       │   │   ├── ImportSummary.tsx
│       │   │   └── useImportContacts.ts
│       │   ├── pages/
│       │   │   ├── CampaignDetailPage.tsx
│       │   │   ├── CampaignReportPage.tsx
│       │   │   ├── CampaignsPage.tsx
│       │   │   ├── ChangePasswordPage.tsx                      # Required at first login
│       │   │   ├── ContactDetailPage.tsx
│       │   │   ├── ContactsPage.tsx
│       │   │   ├── CreateCampaignPage.tsx
│       │   │   ├── DashboardPage.tsx
│       │   │   ├── ErrorPage.tsx                               # After a fault, load again
│       │   │   ├── FollowUpsPage.tsx
│       │   │   ├── ImportContactsPage.tsx
│       │   │   ├── NotFoundPage.tsx
│       │   │   └── TemplatesPage.tsx
│       │   ├── portal/                                         # What a portal is made of
│       │   │   ├── Layout.tsx                                  # Menu and header
│       │   │   ├── Providers.tsx                               # Login and data loading
│       │   │   ├── createRoutes.tsx                            # Page addresses of both portals
│       │   │   ├── index.ts
│       │   │   ├── menu.tsx                                    # Pages in the menu
│       │   │   └── startPortal.tsx                             # Shows the portal in the browser
│       │   ├── reports/
│       │   │   ├── FailureReasons.tsx
│       │   │   ├── ReportTotals.tsx
│       │   │   └── useDashboard.ts
│       │   ├── shared/                                         # Used by many screens
│       │   │   ├── Loaded.tsx                                  # Loading, error or data
│       │   │   ├── SearchField.tsx
│       │   │   ├── links.tsx
│       │   │   ├── useChange.ts                                # Send a change, then load again
│       │   │   └── useFilters.ts                               # Filters in the address
│       │   ├── users/
│       │   │   └── useUsers.ts
│       │   ├── index.ts
│       │   └── testing.tsx                                     # Pretend backend for the tests
│       └── package.json
├── infrastructure/                                             # Server files
│   ├── caddy/
│   │   ├── Caddyfile                                           # Addresses, HTTPS and security headers
│   │   └── Dockerfile                                          # Caddy with both built portals
│   ├── rabbitmq/
│   │   └── rabbitmq.conf
│   ├── postgres/
│   │   └── postgresql.conf
│   ├── oracle/
│   │   └── server-setup.md                                     # Firewall, SSH and Docker
│   ├── monitoring/
│   │   └── uptime-check.md
│   └── check_env.py                                            # Checks settings files in CI and on the server
├── scripts/
│   ├── setup.sh                                                # First-time setup
│   ├── dev.sh                                                  # Start everything on your computer
│   ├── test.sh
│   ├── generate-api-client.sh                                  # Update packages/api-client
│   ├── backup.sh
│   ├── restore.sh
│   ├── deploy.sh
│   └── health-check.sh
├── docs/
│   ├── product/
│   │   ├── prd.md
│   │   └── app-flow.md
│   ├── architecture/
│   │   ├── admin-portal.md                                     # The website for admins
│   │   ├── alerts.md                                           # Problems for admins
│   │   ├── auth.md                                             # How the login works
│   │   ├── auto-replies.md                                     # Automatic replies
│   │   ├── campaigns.md                                        # How campaigns work
│   │   ├── consent.md                                          # How permission and STOP work
│   │   ├── contacts.md                                         # How customers and tags work
│   │   ├── folder-structure.md                                 # This document
│   │   ├── follow-ups.md                                       # Tasks for staff
│   │   ├── imports.md                                          # How Excel and CSV uploads work
│   │   ├── messages.md                                         # How sending works
│   │   ├── reports.md                                          # Results
│   │   ├── staff-portal.md                                     # The website for staff
│   │   ├── templates.md                                        # Message templates
│   │   ├── trd.md
│   │   ├── users.md                                            # How staff accounts work
│   │   ├── webhooks.md                                         # News from Meta
│   │   └── whatsapp-account.md                                 # Connection to Meta
│   ├── database/
│   │   ├── erd.md
│   │   └── schema.sql
│   ├── api/
│   │   └── openapi.json                                        # Generated from the backend
│   └── guides/
│       ├── local-setup.md
│       ├── meta-setup.md                                       # App, test number and webhook
│       ├── add-new-api.md                                      # The steps in section 2
│       ├── ci.md                                               # The automatic checks and how to fix them
│       ├── auth-testing-handbook.md                            # Testing a login system, general reference
│       └── runbook.md                                          # What to do when something fails
├── e2e/                                                        # Full journeys in a real browser (Playwright)
│   ├── playwright.config.ts
│   └── tests/
│       ├── login.spec.ts
│       ├── import-contacts.spec.ts
│       ├── send-campaign.spec.ts
│       └── staff-permissions.spec.ts
├── data/                                                       # Made-up samples only, never real customers
│   ├── sample-contacts.csv
│   ├── sample-contacts.xlsx
│   └── webhook-samples/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                                              # Checks and tests on every change
│   │   └── package.yml                                         # Builds the files to deploy
│   ├── CODEOWNERS                                              # Who reviews what
│   └── pull_request_template.md
├── docker-compose.yml                                          # Services for every environment
├── docker-compose.dev.yml                                      # Extra settings for your computer
├── docker-compose.prod.yml                                     # Extra settings for the server
├── package.json                                                # Frontend workspaces
├── package-lock.json
├── tsconfig.base.json
├── vite.portal.ts                                              # Settings of both portals
├── vitest.config.ts                                            # Portal tests
├── vitest.setup.ts
├── Makefile                                                    # Short commands
├── .env.example                                                # Setting names only
├── .gitignore                                                  # Keeps secrets and customer files out
├── CONTRIBUTING.md                                             # Branches, commits and checks
└── README.md
```

## 6. Version 2

The AI agent becomes one new module, `apps/api/src/modules/agent/`. The automatic reply service calls it only when no keyword matches, so the other modules stay the same.
