# Local setup

You need Python 3.12 or newer and a PostgreSQL database. Run every command in `apps/api`.

## First time

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Put your database address after `DATABASE_URL=` in `.env`. Then:

```bash
python -m core.cli create-secrets   # fills in the blank secrets
python -m core.cli check-db         # checks the connection
python -m alembic upgrade head      # creates the tables
python -m core.cli create-admin     # creates the first admin
```

## Start the API

```bash
python -m uvicorn core.server:create_app --factory --reload
```

Open http://localhost:8000/docs.

## Try the login

Enter `admin` in the `x-portal` box of every request.

1. `POST /auth/login` with your email and password. The answer says `set_up_otp`.
2. `POST /auth/otp/setup`. Type the `secret` into Google Authenticator: choose "Enter a setup key", then "Time based".
3. `POST /auth/otp/confirm` with the 6-digit code. Save the recovery codes, because they are shown only once.
4. `GET /auth/me` shows who is logged in.

From the second login on, use `POST /auth/otp/verify` instead of steps 2 and 3.

## Start the Admin portal

You need [Node.js](https://nodejs.org) 22 or newer. Keep the API running. In a second terminal, in the main project folder:

```bash
npm install          # the first time, and after an update
npm run dev:admin
```

Open http://localhost:5173 and log in with the account from `create-admin`. Use exactly this address, because the API refuses logins from `127.0.0.1` or another port. If you already set up the authenticator app, the portal asks only for its code.

## Start the Staff portal

In one more terminal, in the main project folder:

```bash
npm run dev:staff
```

Open http://localhost:5174. First create a staff account in the Admin portal, on the page Staff. An admin account does not work here. Both portals can be open at the same time.

## Create a staff account without the portal

1. Log in as the admin. Copy the `csrf_token` from the answer of `POST /auth/refresh` or `GET /auth/me`.
2. Open `POST /users`. Enter `admin` in `x-portal`, the token in `x-csrf-token`, and a name and email in the body.
3. Copy the `temporary_password` from the answer. It is shown only once.
4. Log in with `POST /auth/login`, this time with `staff` in `x-portal`.
5. Set a new password with `POST /auth/change-password`, using the `csrf_token` of the staff login. Until then, every other API refuses this user.

## Send messages

Sending needs RabbitMQ, which runs in [Docker Desktop](https://www.docker.com/products/docker-desktop/). In the main project folder:

```bash
docker compose up -d
```

Put this in `apps/api/.env`:

```text
RABBITMQ_URL=amqp://app:local-only@localhost:5672/
```

Then keep three more terminals open beside the API, all in `apps/api` with `.venv` active:

```bash
python -m workers.dispatcher   # chooses messages and runs the other background jobs
python -m workers.sender       # sends them
python -m workers.event_processor   # handles statuses, replies and our answers, see meta-setup.md
```

Stop them with Ctrl + C. The first real message:

1. `python -m core.cli check-whatsapp` must say "WhatsApp connected". If it says that sending is paused, an admin must call `POST /settings/whatsapp/resume`.
2. Call `POST /templates/sync` as admin, and choose a template with `can_use: true` from `GET /templates`.
3. Add your own number as a customer and record consent. It must also be a recipient on Meta's test page.
4. Create a campaign and call `POST /campaigns/{id}/test` with your number.

## Other commands

| Command | Use |
| --- | --- |
| `python -m alembic upgrade head` | Run it after every `git pull` that adds a database change |
| `python -m core.cli check-whatsapp` | Checks the WhatsApp settings with Meta |
| `python -m core.cli reset-password` | The only admin forgot the password |
| `python -m core.cli reset-otp` | The only admin lost the phone and the recovery codes |
| `python -m core.cli add-example-replies` | You want to try automatic replies with the test number |

Keep real customer data out of the development database.
