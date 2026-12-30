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

## Other commands

| Command | Use |
| --- | --- |
| `python -m core.cli reset-password` | An admin forgot the password |
| `python -m core.cli reset-otp` | An admin lost the phone and the recovery codes |

Keep real customer data out of the development database.
