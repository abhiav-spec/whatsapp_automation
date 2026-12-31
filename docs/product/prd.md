# WhatsApp marketing automation PRD

Dec 29, 2026 · Abhinav

## Summary

The company will build an internal tool that sends approved marketing messages to its customers on WhatsApp. It connects directly to Meta’s official WhatsApp Cloud API, with no Twilio or other reseller.

Staff import customer numbers, choose an approved message and an audience, then send or schedule the campaign. The tool messages only customers who gave permission, stops when a customer opts out, and reports the result of every campaign.

## Goals and scope

Version 1 succeeds when marketing staff can run a full campaign without a developer. The targets below are proposals for the company to confirm.

| Measure | Proposed target |
| --- | --- |
| Messages sent to customers without recorded consent | 0 |
| Messages sent to customers after their opt-out is recorded | 0 |
| Customers who receive the same campaign twice | 0 |
| Sent messages with a final status or failure reason | 95% or more within 24 hours |
| Time to set up a campaign from an approved template | Under 10 minutes |

**In version 1:** contact import, consent records, templates, campaigns, scheduling, opt-outs, automatic keyword replies, follow-ups, delivery status and reports.

**Not in version 1:** AI chatbot, live chat inbox, SMS or voice, payments, a customer-facing app, and use by other companies.

## Users and main flow

The tool has two portals with separate login pages: an Admin portal and a Staff portal. Customers use only WhatsApp.

| What they can do | Admin portal | Staff portal |
| --- | --- | --- |
| Import contacts and record consent | Yes | Yes |
| Create, test, send and schedule campaigns | Yes | Yes |
| Pause or cancel campaigns | Any campaign | Own campaigns |
| View campaigns and reports | All staff | Own campaigns |
| Record a customer’s opt-out | Yes | Yes |
| Reverse an opt-out after new consent | Yes | No |
| Add, disable or reset staff accounts | Yes | No |
| View staff activity | Yes | No |
| Export customer data | Yes | No |
| Change WhatsApp settings | Yes | No |

Only an admin can create staff accounts, and there is no public sign-up page. The admin enters the staff member’s name and email, and the tool creates a temporary password. The staff member must change it at first login. Disabling an account blocks access immediately but keeps its campaign history. The first admin account is created during installation.

A campaign runs in six steps:

1. A staff member imports a customer list from Excel or CSV.
2. The tool cleans the numbers, removes duplicates and shows any rejected rows.
3. They pick an approved template and an audience.
4. The tool shows the number of eligible customers, a message preview and the estimated cost.
5. They send a test to their own number, then confirm or schedule the campaign.
6. The tool sends the messages and updates the report as statuses arrive.

## Features

Every feature below is required for version 1.

| ID | Feature | Done when |
| --- | --- | --- |
| F1 | Separate portal logins | Admin and Staff portals each have a login page, a staff account cannot open the Admin portal, and the backend checks the role on every request |
| F2 | Contact import | An Excel or CSV file loads, Indian numbers are saved as 91 plus 10 digits, duplicates merge and bad rows are listed with a reason |
| F3 | Consent record | Each contact stores consent status, source and date; a contact without consent cannot be messaged |
| F4 | Customer groups | Staff can tag contacts and select an audience by tag |
| F5 | Templates | Approved templates load from Meta with their variables, and unapproved ones cannot be selected |
| F6 | Campaign sending | Staff can preview, test, send now, schedule, pause and cancel |
| F7 | Safe sending | Sending stays within Meta’s limit, a contact gets each campaign once, and an unclear result is flagged instead of resent |
| F8 | Delivery status | Accepted, sent, delivered, read and failed statuses are saved from Meta’s webhook |
| F9 | Opt-out | A reply of STOP, or an opt-out added by staff, blocks all later marketing messages, including those already queued |
| F10 | Reports | Each campaign shows totals by status, opt-outs, failure reasons and estimated cost, with CSV export |
| F11 | Staff activity | Admins can see, for each staff member, logins, contact imports, consent changes, campaigns and messages sent, with the time of each |
| F12 | Automatic replies | Admins can edit keyword replies, each customer message gets at most one reply, and a request for a person opens a follow-up for staff |

Read counts will be lower than actual reads, because customers can turn off read receipts.

## WhatsApp rules and consent

Having a customer’s number is not permission to message them. Meta can restrict an account that breaks these rules, so the tool enforces them.

- **Consent:** the customer must have agreed to receive messages from the company.
- **Opt-out:** every request to stop must be honoured, whether it comes through WhatsApp, a call or a shop visit.
- **Templates:** a campaign can use only a template approved by Meta.
- **Replies:** free-form replies are allowed only within 24 hours of the customer’s last message.
- **Products:** some categories are banned or restricted, including tobacco, medical products and real-money gambling. The company must check its products before starting.

These rules come from the [WhatsApp Business Messaging Policy](https://whatsappbusiness.com/policy/). The company should also have its consent wording checked against Indian data protection and marketing law.

Existing customers without recorded consent stay blocked until they agree, for example at billing, on the website or on a signed form.

## Technical design

The system is one Python backend, one database, a send worker and two portals.

![How the system fits together: Only the backend and worker talk to WhatsApp](../images/system-overview.png)

The worker checks consent and opt-out again just before each send, so a late STOP is still respected.

| Part | Technology |
| --- | --- |
| Backend and webhook | Python, FastAPI, Uvicorn |
| WhatsApp connection | WhatsApp Cloud API through httpx |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Send worker | Python processes connected through a RabbitMQ message queue |
| Admin and Staff portals | Two React apps in TypeScript, using the same backend |
| Hosting | Docker on a small Linux server, Caddy for HTTPS |
| Error tracking | Sentry |

PostgreSQL keeps the permanent record of every message, so a queue failure does not lose any.

### Data stored

| Record | Main fields |
| --- | --- |
| Contact | Name, phone, tags, consent status, source and date, opt-out date |
| Template | Name, language, category, variables, approval status |
| Campaign | Name, template, audience, schedule, status, created by |
| Message | Contact, campaign, WhatsApp message ID, status, error, timestamps |
| Staff user | Name, email, role, password hash |
| Activity log | User, action, record, time |

### Security

- The access token, App Secret and database password stay in server environment settings, never in code, the portals or logs.
- The backend verifies Meta’s signature on every webhook request.
- All traffic uses HTTPS, and the database is not open to the internet.
- The database is backed up daily, and a restore is tested before launch.
- Customer data can be exported or deleted when a customer asks.

## Message cost and limits

Meta charges ₹0.8631 for each marketing message delivered in India, plus 18% GST, as [reported for October 2026](https://www.freepressjournal.in/tech/how-much-does-india-have-to-pay-for-whatsapp-messages-from-october-1). The rate should be checked again before launch.

| Messages delivered | Before GST (₹) | With 18% GST (₹) |
| --- | --- | --- |
| 1,000 | 863 | 1,018 |
| 5,000 | 4,316 | 5,092 |
| 10,000 | 8,631 | 10,185 |

Server hosting and development are extra.

A new Meta business account can message 250 different people in 24 hours. Verifying the business is one way to qualify for 2,000, and the limit can then grow to 10,000, 100,000 and unlimited ([Meta messaging limits](https://developers.facebook.com/documentation/business-messaging/whatsapp/messaging-limits)). All phone numbers in the account share this limit.

Meta may also hold back marketing messages to people who have recently received many, so some messages will not be delivered.

## Delivery plan

Work can start on Meta’s free test number while the company arranges access to its real account.

1. **Connection:** send one approved template to a test phone and receive its status.
2. **Contacts and consent:** import, number cleaning, duplicates, consent and opt-out.
3. **Campaigns:** audience, preview, scheduling, send worker and limits.
4. **Portals and reports:** Staff portal, Admin portal, reports and staff activity.
5. **Pilot:** send to a small group of customers who gave consent, then review failures, opt-outs and message quality.
6. **Launch:** increase the audience in steps, within Meta’s limit.

### Needed from the company

- [ ] Developer access to the Meta Business account and app
- [ ] Business verification completed
- [ ] Payment method added in Meta
- [ ] Phone number chosen for WhatsApp messages
- [ ] App ID, Messaging account ID (the old WhatsApp Business Account ID) and Phone Number ID
- [ ] Permanent access token and App Secret, shared through a password manager
- [ ] Customer list with proof of consent
- [ ] First marketing messages for template approval

### Risks

| Risk | How it is reduced |
| --- | --- |
| Customers block or report the number | Message only people with consent, start small and limit how often each person is contacted |
| Meta rejects a template | Submit templates early and keep a second version ready |
| Campaign is larger than the daily limit | Split it across days automatically |
| Access token leaks | Restrict who can see it and replace it immediately |
| Meta changes prices or rules | Keep the rate as a setting and review the policy before large campaigns |

## Open questions

1. How many customer numbers does the company have?
2. How many of those customers agreed to receive messages, and where is that recorded?
3. What does the company sell, and is any of it restricted by WhatsApp?
4. How many campaigns will run each month, and in which languages?
5. Which phone number will be used, and is it already active on WhatsApp?
6. How many admins and staff will use the portals?
7. Who approves this document, and what is the target launch date?
