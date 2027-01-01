# CI guide

CI (continuous integration) checks the code automatically on GitHub. Five checks run on every pull request, and all five must pass before it is merged. The working rules are in [CONTRIBUTING.md](../../CONTRIBUTING.md).

For how to test a login system in general, see the [auth testing handbook](auth-testing-handbook.md).

## When it runs

| Event | CI | Package |
| --- | --- | --- |
| A pull request is opened or updated, drafts included | Yes | Yes |
| A change is merged into `main` | Yes | Yes |
| A version tag such as `v1.0.0` is pushed | No | Yes |

A new push to a pull request cancels the older run, so you only wait for the latest code.

## The five checks

| Check | File | What it does | Fails when |
| --- | --- | --- | --- |
| Backend | `ci.yml` | Installs `apps/api`, runs `ruff`, then runs every test with an empty PostgreSQL 18 and RabbitMQ 4 | Packages do not install, or a code or test error is found |
| Frontend | `ci.yml` | Runs `npm ci`, every portal test, then builds the portals | A test or type is wrong, the build breaks, or `package-lock.json` is missing or out of date |
| Config | `ci.yml` | Checks every `.env.example`, and that no `.env` file is in Git | A real value, a repeated setting, a badly written line or a committed `.env` file is found |
| Secret scan | `ci.yml` | Runs gitleaks over the whole Git history | A password or token is found in any commit |
| Package | `package.yml` | Builds the files for deployment and keeps them for 14 days | The build or the packing step breaks |

Both files are in `.github/workflows/`.

## How a change moves

```mermaid
flowchart TD
    A[Create a branch from main] --> B[Write the code]
    B --> C[Run the checks on your computer]
    C --> D[Push and open a draft pull request]
    D --> E{All five checks green?}
    E -- No --> F[Read the log and fix it on the same branch]
    F --> D
    E -- Yes --> G[Mark ready and get it reviewed]
    G --> H[Squash and merge]
    H --> I[Checks run again on main]
```

## Run the checks before you push

From the main project folder:

```bash
pip install ruff==0.8.4
ruff check apps/api
ruff format --check apps/api
git ls-files '*.env.example' | xargs python3 infrastructure/check_env.py --lint
```

### Run the backend tests

In `apps/api`, with `.venv` active:

```bash
pip install -e ".[test]"
python -m pytest
```

Without a test database, only the tests that need no database run. For all of them, start an empty PostgreSQL and RabbitMQ with Docker:

```bash
docker run -d --name wa-test -p 5433:5432 -e POSTGRES_DB=whatsapp_test -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18
docker run -d --name wa-test-queue -p 5673:5672 -e RABBITMQ_DEFAULT_VHOST=whatsapp_test rabbitmq:4
export TEST_DATABASE_URL=postgresql://postgres@localhost:5433/whatsapp_test
export TEST_RABBITMQ_URL=amqp://guest:guest@localhost:5673/whatsapp_test
python -m pytest
```

The tests delete everything in that database and queue, so they refuse any name that does not end in `_test`. They never read `.env`. Never use the Neon database here.

### Run the portal tests

In the main project folder, with Node.js 22 or newer:

```bash
npm ci
npm test
npm run build
```

## When a check fails

1. Open the pull request and select the red check.
2. Find the **first** error in the log, not the last.
3. Fix it on the same branch and push. The checks start again by themselves.

| Check | Usual cause | Fix |
| --- | --- | --- |
| Backend | A code style error | Run `ruff check --fix apps/api` and `ruff format apps/api` |
| Backend | A failed test | Read the `FAILED` lines at the end of the log. Fix the code, not the test, unless the rule itself changed |
| Frontend | The lock file does not match `package.json` | Run `npm install`, then commit `package-lock.json` |
| Config | A real value in `.env.example` | Leave the value blank and keep the real one in `.env` |
| Secret scan | A password or token was committed | See below |
| Package | A build error | Check Frontend first; if it is green, read the Assemble step |

Never switch a check off to make it green.

### If a secret was committed

1. Replace the password or token first. Treat the old one as stolen.
2. Tell the project owner straight away.
3. Then remove it from the Git history. Deleting the line in a new commit is not enough, because the old commit still has it.

## Adding a new setting

Add it to the right `.env.example` in the same pull request, with a blank value and marks in the comment:

```text
WHATSAPP_ACCESS_TOKEN= # [required][secret][per-env]
```

| Mark | Meaning |
| --- | --- |
| `[required]` | The server must have a value |
| `[secret]` | It is a password, token or key |
| `[per-env]` | It differs between staging and production |

Before a deployment, this command compares a server's real settings with the example. It never prints the values:

```bash
python3 infrastructure/check_env.py --check apps/api/.env.example /path/to/real.env
```

## The package

Package creates `build-<commit>`, which you can download from its run in the Actions tab. It holds the API, the built portals when they exist, the server files, `.env.example` and `BUILD_INFO`, which records the commit and build time. Deployment will use these same files, so the server gets exactly what was checked.

## Not set up yet

| Item | When |
| --- | --- |
| Backend tests | After the `auth` module |
| Type checks, database migration check and Docker image build | With the backend code |
| Portal builds | When the portals have code |
| Branch protection on `main` | It must be switched on in the GitHub settings; until then, nothing stops a merge before the checks finish |
| Deployment to staging and production | When there is a server |
