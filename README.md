# WhatsApp marketing automation

Sends approved marketing messages to customers who gave consent, replies to them automatically, and reports the results.

**Status:** the database, login, staff accounts, customers, tags, consent, file uploads, the connection to WhatsApp, message templates, campaigns, sending, delivery statuses, STOP, automatic replies, follow-ups, reports and alerts work in the backend. Both portals are complete. Files that are not ready hold a one-line description and no code yet. To run it, see [docs/guides/local-setup.md](docs/guides/local-setup.md).

| Folder | Contents |
| --- | --- |
| `apps/api` | FastAPI backend and background workers |
| `apps/admin-portal` | React portal for admins |
| `apps/staff-portal` | React portal for staff |
| `packages` | Code shared by both portals |
| `infrastructure` | Caddy, RabbitMQ, PostgreSQL and server files |
| `scripts` | Setup, test, backup and deploy commands |
| `docs` | Plans, database schema and guides |
| `e2e` | Browser tests |

Start with [docs/architecture/folder-structure.md](docs/architecture/folder-structure.md). It lists every module and the steps to build one API. The login design is in [docs/architecture/auth.md](docs/architecture/auth.md). Staff accounts are explained in [docs/architecture/users.md](docs/architecture/users.md). Customers and tags are explained in [docs/architecture/contacts.md](docs/architecture/contacts.md), their permission in [docs/architecture/consent.md](docs/architecture/consent.md), and file uploads in [docs/architecture/imports.md](docs/architecture/imports.md). The connection to Meta is explained in [docs/architecture/whatsapp-account.md](docs/architecture/whatsapp-account.md), and message templates in [docs/architecture/templates.md](docs/architecture/templates.md). Campaigns are explained in [docs/architecture/campaigns.md](docs/architecture/campaigns.md), and sending in [docs/architecture/messages.md](docs/architecture/messages.md). News from Meta is explained in [docs/architecture/webhooks.md](docs/architecture/webhooks.md), and automatic replies in [docs/architecture/auto-replies.md](docs/architecture/auto-replies.md). Tasks for staff are explained in [docs/architecture/follow-ups.md](docs/architecture/follow-ups.md), results in [docs/architecture/reports.md](docs/architecture/reports.md), and problems for admins in [docs/architecture/alerts.md](docs/architecture/alerts.md). The website for admins is explained in [docs/architecture/admin-portal.md](docs/architecture/admin-portal.md), and the one for staff in [docs/architecture/staff-portal.md](docs/architecture/staff-portal.md).

Read [CONTRIBUTING.md](CONTRIBUTING.md) before making a change. Never commit `.env` files, access tokens or customer lists.
