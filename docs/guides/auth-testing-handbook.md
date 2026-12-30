# Auth testing and CI/CD handbook

Dec 30, 2026 · Abhinav

This is a general reference with Node.js examples. The checks this project really runs are in [ci.md](ci.md).

## System map

Auth testing has four parts: the test layers, the attacks they must stop, the tools that run them, and the CI gates that block a bad change.

```mermaid
mindmap
  root((Auth testing and CI/CD))
    Test layers
      Unit
        Token rules
        OTP codes
        Role middleware
      Integration
        Login and MFA
        Token rotation
        Session end
      End to end
        Full login journey
        Smoke test after deploy
      Security
        Forged tokens
        Brute force
        Dynamic scan
    Security vectors
      Tokens
        Wrong algorithm
        Changed payload
        Replay after rotation
      Passwords and OTP
        Guessing
        Code reuse
        Account discovery
      Access
        Staff calls admin API
        Disabled user
        Ended session
    Tooling
      Jest
      Supertest
      PostgreSQL
      Redis
      Testcontainers
      gitleaks and npm audit
    CI gates
      Lint and secret scan
      Unit tests
      Integration tests
      Security tests and audit
      Staging smoke test
      Production approval
```

## Test types compared

Write many unit tests, enough integration tests to cover every rule the database enforces, and only a few end-to-end tests. Security tests are integration tests written from the attacker’s side.

| Test type | Tests | Time | What is real | What is replaced | Infrastructure cost | Finds | Cannot find |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Unit | 33 | 0.3 s | One function | Database, clock | None | Wrong token, OTP and role rules | Wrong SQL, race conditions |
| Integration | 19 | 2.5 s | API, PostgreSQL, Redis | Nothing | 2 containers | Broken rotation, sessions that do not end, race conditions | Wrong server settings |
| Security | 15 | 3.6 s | API, PostgreSQL, Redis | Only a broken Redis or database | 2 containers | Forged tokens, guessing, leaked details | Unknown attacks |
| End to end | 2 | 0.5 s plus start | A running server | Nothing | 2 containers and the API | Parts that do not fit together | The exact cause |
| Smoke | 2 | Under 1 s | The deployed system | Nothing | The deployed system | A failed deployment | Wrong business rules |

Counts and times come from one run of the reference project on a Linux machine. CI is slower, because it also starts containers.

| Auth part | Unit | Integration | Security | End to end |
| --- | --- | --- | --- | --- |
| Login | Settings | Success, wrong input | Guessing, same answer for every failure | Yes |
| Access token (JWT) | Every claim, expiry, algorithm | Used on each request | Forged through the API | Yes |
| Token rotation | – | Rotation, reuse, race, expiry | Protected cookie | Yes |
| OTP and MFA | RFC 6238 values, time window | Finish login, race | Guess limit, token swap | Yes |
| Roles (RBAC) | Middleware | – | Staff calls admin API | Yes |
| Session end | – | Logout, disabled user, expired session | – | Yes |

## Reference project

The examples come from one small, working project: Node.js 22, Express 5, PostgreSQL, Redis, Jest 30 and Supertest 7. The complete project is in `auth-reference.zip`, which is not part of this repository. The sections below show the parts that matter most.

```text
auth-reference/
├── migrations/001_auth.sql       # users, sessions, refresh_tokens
├── src/
│   ├── server.js                 # connects and starts
│   ├── app.js                    # routes; receives db, redis and config
│   ├── auth-service.js           # login, OTP, refresh, logout
│   ├── middleware.js             # authenticate, requireRole
│   ├── tokens.js  totp.js        # JWT and OTP rules
│   └── limiter.js                # counts tries in Redis
├── scripts/                      # migrate, seed, deploy, rollback
├── tests/
│   ├── helpers/                  # setup, test users, race helper
│   ├── unit/  integration/  security/  e2e/  smoke/
├── jest.config.js                # one Jest project per layer
└── .github/workflows/ci.yml
```

`createApp({ db, redis, config })` receives everything from outside. This one choice lets a test pass a real database, a broken one or production settings without changing the code.

### How the login works

```mermaid
sequenceDiagram
  participant U as User
  participant A as API
  participant R as Redis
  participant D as PostgreSQL
  U->>A: Email and password
  A->>R: Count this try
  alt More than 5 tries in 15 minutes
    A-->>U: 429
  else Allowed
    A->>D: Find the user
    A->>A: Check the Argon2 hash, even for an unknown email
    alt Wrong
      A-->>U: 401, same answer for every reason
    else Admin
      A-->>U: MFA token, 5 minutes
      U->>A: MFA token and 6-digit code
      A->>D: Lock the user, check the code, save its time step
      A->>D: Create session and refresh token hash
      A-->>U: Access token and refresh cookie
    else Staff
      A->>D: Create session and refresh token hash
      A-->>U: Access token and refresh cookie
    end
  end
```

### Tables

The database refuses unsafe rows by itself: a password that is not an Argon2id hash, or an admin without MFA.

```sql
CREATE TABLE users (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email          text NOT NULL UNIQUE CHECK (email = lower(email)),
  password_hash  text NOT NULL CHECK (password_hash LIKE '$argon2id$%'),
  role           text NOT NULL CHECK (role IN ('admin', 'staff')),
  is_active      boolean NOT NULL DEFAULT true,
  totp_secret    bytea,             -- encrypted; NULL means no MFA
  totp_last_step bigint,            -- stops a code from being used twice
  CHECK (role <> 'admin' OR totp_secret IS NOT NULL)
);

CREATE TABLE sessions (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz
);

CREATE TABLE refresh_tokens (
  token_hash bytea PRIMARY KEY,     -- never the token itself
  session_id uuid NOT NULL REFERENCES sessions (id) ON DELETE CASCADE,
  expires_at timestamptz NOT NULL,
  used_at    timestamptz
);
```

### Settings

| Variable | Used by | Where it comes from |
| --- | --- | --- |
| `DATABASE_URL`, `REDIS_URL` | The API | `.env` on a computer, the server’s secrets in production |
| `JWT_SECRET`, `OTP_KEY` | The API | Created once per environment, never shared between them |
| `TEST_DATABASE_URL`, `TEST_REDIS_URL` | Integration and security tests | CI services, or Testcontainers when blank |
| `BASE_URL` | End-to-end and smoke tests | The address of the running system |

### Run it

```bash
npm ci
npm run test:unit          # needs nothing else
npm run test:integration   # needs Docker, or the two TEST_ variables
npm run test:security
```

## Unit tests

Unit tests prove the rules that need no database: which tokens are genuine, which OTP codes count, and which roles may pass.

### Scope and tools

| Item | Choice |
| --- | --- |
| Validates | Token claims, algorithm and expiry; OTP time window; role middleware; settings |
| Replaced | The database, with `jest.fn()`; the clock, with Jest fake timers |
| Never replaced | The JWT library and the crypto code, because they are what is being checked |
| Runner and assertions | Jest |
| Test database | None |

### Flow

```mermaid
flowchart TD
  A[Token arrives] --> B{Signed with our key and HS256?}
  B -- No --> X[Refused]
  B -- Yes --> C{Our issuer, and an access token?}
  C -- No --> X
  C -- Yes --> D{Expiry present and not passed?}
  D -- No --> X
  D -- Yes --> E{Has a user?}
  E -- No --> X
  E -- Yes --> F[Claims returned]
```

### Code under test

```js
function verify(token, audience, secret) {
  try {
    // Name the algorithm. Never let the token choose it.
    const claims = jwt.verify(token, secret, { algorithms: ['HS256'], issuer: ISSUER, audience });
    return claims.sub && claims.exp ? claims : null;
  } catch {
    return null;
  }
}
```

### Token tests

The second test matters most. It proves the hand-made token is valid, so every refusal after it has exactly one cause.

```js
// tests/unit/tokens.test.js
const crypto = require('node:crypto');
const jwt = require('jsonwebtoken');
const { signAccess, signMfa, verifyAccess } = require('../../src/tokens');

const SECRET = crypto.randomBytes(48).toString('base64url');
const START = new Date('2026-01-01T00:00:00Z');
const good = { sub: 'user-1', sid: 'session-1' };
const forever = { algorithm: 'HS256', issuer: 'auth-reference', audience: 'access' };
const options = { ...forever, expiresIn: 60 };

beforeEach(() => jest.useFakeTimers({ now: START }));
afterEach(() => jest.useRealTimers());

test('a genuine token is accepted until its 15 minutes end', () => {
  const token = signAccess('user-1', 'session-1', SECRET);
  jest.setSystemTime(START.getTime() + 899_000);
  expect(verifyAccess(token, SECRET)).toMatchObject(good);
  jest.setSystemTime(START.getTime() + 900_000);
  expect(verifyAccess(token, SECRET)).toBeNull();
});

test('the hand-made token below is valid, so each refusal has one cause', () => {
  expect(verifyAccess(jwt.sign(good, SECRET, options), SECRET)).toMatchObject(good);
});

test.each([
  ['another key', () => jwt.sign(good, 'x'.repeat(64), options)],
  ['another algorithm', () => jwt.sign(good, SECRET, { ...options, algorithm: 'HS512' })],
  ['no signature', () => jwt.sign(good, '', { ...options, algorithm: 'none' })],
  ['another issuer', () => jwt.sign(good, SECRET, { ...options, issuer: 'someone' })],
  ['an MFA token', () => signMfa('user-1', SECRET)],
  ['no user', () => jwt.sign({ sid: 'session-1' }, SECRET, options)],
  ['no expiry', () => jwt.sign(good, SECRET, forever)],
  ['not a token', () => 'not.a.token'],
  ['nothing', () => undefined],
])('refuses a token with %s', (_name, make) => {
  expect(verifyAccess(make(), SECRET)).toBeNull();
});

test('refuses a changed payload', () => {
  const [head, body, signature] = signAccess('user-1', 'session-1', SECRET).split('.');
  const claims = { ...JSON.parse(Buffer.from(body, 'base64url')), sub: 'user-2' };
  const changed = Buffer.from(JSON.stringify(claims)).toString('base64url');
  expect(verifyAccess(`${head}.${changed}.${signature}`, SECRET)).toBeNull();
});
```

### Role middleware tests

```js
// tests/unit/middleware.test.js (part)
const { requireRole } = require('../../src/middleware');

test('lets the right role through', () => {
  const next = jest.fn();
  requireRole('admin')({ user: { role: 'admin' } }, {}, next);
  expect(next).toHaveBeenCalledTimes(1);
});

test.each([
  ['the wrong role', { user: { role: 'staff' } }, 403],
  ['nobody logged in', {}, 401],
])('stops %s', (_name, req, status) => {
  const next = jest.fn();
  expect(() => requireRole('admin')(req, {}, next)).toThrow(expect.objectContaining({ status }));
  expect(next).not.toHaveBeenCalled();
});
```

### Add them to a repository

1. Install the runner: `npm i -D jest`.
2. Put the files in `tests/unit/`, named after the source file they check.
3. Add a `unit` project to `jest.config.js` without any setup file, so it can never wait for a database.
4. Create keys inside the test with `crypto.randomBytes`. A key written in the file also triggers the secret scan.
5. Run `npm run test:unit` before every commit.

## Integration tests

Integration tests carry most of the proof for sessions and token rotation, because those rules live in SQL and in database locks. A mocked database would pass while the real one fails.

### Scope and tools

| Item | Choice |
| --- | --- |
| Validates | Login, MFA, rotation, reuse, logout, disabled users, race conditions |
| Replaced | Nothing |
| Requests | Supertest, against the app from `createApp` |
| Database | PostgreSQL 18 and Redis 8: service containers in CI, Testcontainers on a computer |
| Clean start | Tables emptied and Redis cleared before every test |

### Flow

```mermaid
flowchart TD
  A[Refresh request] --> B[Lock the session row]
  B --> C{Token known and login still open?}
  C -- No --> X[401]
  C -- Yes --> D{Already used?}
  D -- Yes --> E[End the whole login] --> X
  D -- No --> F{Expired?}
  F -- Yes --> X
  F -- No --> G[Mark as used]
  G --> H[Save the hash of a new token]
  H --> I[200, new pair]
```

### Code under test

The `401` is thrown after the transaction. If it were thrown inside, the rollback would undo the ended login.

```js
async function refresh(token) {
  const result = await inTransaction(async (client) => {
    const { rows } = await client.query(
      `SELECT t.*, s.user_id FROM refresh_tokens t
         JOIN sessions s ON s.id = t.session_id JOIN users u ON u.id = s.user_id
        WHERE t.token_hash = $1 AND s.revoked_at IS NULL AND s.expires_at > now() AND u.is_active
          FOR UPDATE OF s, t`,
      [hashToken(token)],
    );
    const saved = rows[0];
    if (!saved) return null;
    if (saved.used_at) {
      // Two people hold this token. End the login for both.
      await client.query('UPDATE sessions SET revoked_at = now() WHERE id = $1', [saved.session_id]);
      return null;
    }
    if (saved.expires_at <= new Date()) return null;
    await client.query('UPDATE refresh_tokens SET used_at = now() WHERE token_hash = $1', [saved.token_hash]);
    return issue(client, saved.user_id, saved.session_id);
  });
  if (!result) throw new ApiError(401, 'login_again'); // after COMMIT, so the ended session is saved
  return result;
}
```

### Database setup and teardown

This file runs once before all tests. It refuses any database whose name does not end in `_test`, so a wrong variable cannot delete real data.

```js
// tests/helpers/global-setup.js
const crypto = require('node:crypto');
const { Client } = require('pg');
const { migrate } = require('../../scripts/migrate');

/** Runs once. Uses the CI services, or starts containers on a developer's computer. */
module.exports = async () => {
  if (!process.env.TEST_DATABASE_URL) {
    if (process.env.CI) throw new Error('TEST_DATABASE_URL is missing');
    const { PostgreSqlContainer } = require('@testcontainers/postgresql');
    const { RedisContainer } = require('@testcontainers/redis');
    const postgres = await new PostgreSqlContainer('postgres:18').withDatabase('auth_test').start();
    const redis = await new RedisContainer('redis:8').start();
    process.env.TEST_DATABASE_URL = postgres.getConnectionUri();
    process.env.TEST_REDIS_URL = redis.getConnectionUrl();
  }
  const url = process.env.TEST_DATABASE_URL;
  if (!new URL(url).pathname.endsWith('_test')) {
    throw new Error('The test database name must end in _test, because its data is deleted');
  }
  const client = new Client({ connectionString: url });
  await client.connect();
  await client.query('DROP SCHEMA public CASCADE; CREATE SCHEMA public');
  await client.end();
  await migrate(url);
  process.env.TEST_JWT_SECRET = crypto.randomBytes(48).toString('base64url');
  process.env.TEST_OTP_KEY = crypto.randomBytes(32).toString('base64');
};
```

### Session and rotation tests

```js
// tests/integration/sessions.test.js (main cases)
const { refreshCookie, useApi } = require('../helpers/api');
const { race } = require('../helpers/race');

const api = useApi();
let login;

beforeEach(async () => {
  await api.addUser({ email: 'staff@example.com' });
  login = await api.login('staff@example.com');
});

const isLoggedIn = async (access) => (await api.get('/me', access)).status === 200;

test('a refresh gives a new pair, and the new pair works', async () => {
  const answer = await api.refresh(login.cookie);
  expect(answer.status).toBe(200);
  expect(refreshCookie(answer)).not.toBe(login.cookie);
  expect(await isLoggedIn(answer.body.accessToken)).toBe(true);
  expect((await api.refresh(refreshCookie(answer))).status).toBe(200);
});

test('using an old refresh token ends the login for everyone who holds it', async () => {
  const answer = await api.refresh(login.cookie);
  expect((await api.refresh(login.cookie)).status).toBe(401);
  expect(await isLoggedIn(answer.body.accessToken)).toBe(false);
  expect((await api.refresh(refreshCookie(answer))).status).toBe(401);
});

test('one token sent eight times at once is used only once', async () => {
  const send = async () => api.refresh(login.cookie);
  const answers = await race(api.db, 'refresh_tokens', Array(8).fill(send));
  expect(answers.filter((a) => a.status === 200)).toHaveLength(1);
  const { rows } = await api.db.query('SELECT count(*)::int AS n FROM refresh_tokens');
  expect(rows[0].n).toBe(2); // the first token and one new token
});

test('an expired refresh token is refused', async () => {
  await api.db.query("UPDATE refresh_tokens SET expires_at = now() - interval '1 second'");
  expect((await api.refresh(login.cookie)).status).toBe(401);
});

test('logout ends this login at once and leaves the other one open', async () => {
  const other = await api.login('staff@example.com');
  const answer = await api.post('/auth/logout').set('Authorization', `Bearer ${login.access}`);
  expect(answer.status).toBe(204);
  expect(await isLoggedIn(login.access)).toBe(false);
  expect((await api.refresh(login.cookie)).status).toBe(401);
  expect(await isLoggedIn(other.access)).toBe(true);
});

test.each([
  ['a disabled user', 'UPDATE users SET is_active = false'],
  ['an expired session', "UPDATE sessions SET expires_at = now() - interval '1 second'"],
])('%s loses access before the token expires', async (_name, sql) => {
  await api.db.query(sql);
  expect(await isLoggedIn(login.access)).toBe(false);
  expect((await api.refresh(login.cookie)).status).toBe(401);
});
```

### Test race conditions exactly

`Promise.all` alone does not prove a lock works. With the locks removed from this project, the `Promise.all` version still passed. The helper below holds a table lock until every request is waiting at the same point, and then it caught the missing locks.

```js
// tests/helpers/race.js
const { Client } = require('pg');

async function race(db, table, requests) {
  const holder = new Client({ connectionString: process.env.TEST_DATABASE_URL });
  await holder.connect();
  try {
    await holder.query(`BEGIN; LOCK TABLE ${table} IN SHARE MODE`); // others may read, not write
    const answers = Promise.all(requests.map((send) => send()));
    const stopAt = Date.now() + 5000;
    for (;;) {
      const { rows } = await db.query(
        "SELECT count(*)::int AS n FROM pg_stat_activity WHERE datname = current_database() AND wait_event_type = 'Lock'",
      );
      if (rows[0].n >= requests.length) break;
      if (Date.now() > stopAt) throw new Error(`Only ${rows[0].n} requests are waiting`);
    }
    await holder.query('COMMIT');
    return await answers;
  } finally {
    await holder.end();
  }
}

module.exports = { race };
```

Keep the number of requests below the size of the connection pool, which is 10 by default in `pg`.

### Add them to a repository

1. Install the tools: `npm i -D supertest @testcontainers/postgresql @testcontainers/redis`.
2. Copy `tests/helpers/` and set `globalSetup` for the `integration` project in `jest.config.js`.
3. Create users inside each test with `addUser`. Shared seed data makes tests depend on each other.
4. Empty the tables in `beforeEach`, not `afterEach`. A crashed test then cannot spoil the next one.
5. Run with `--runInBand`, because all files share one database.

## End-to-end API tests

Two journeys against a running server prove that the real settings, migrations, cookies and network work together. Every further rule belongs in a faster layer.

### Scope and tools

| Item | Choice |
| --- | --- |
| Validates | The whole admin journey, and that staff stay out of admin APIs |
| Replaced | Nothing; the API runs as its own process |
| Requests | Node’s built-in `fetch` |
| Test users | Created by `npm run seed`, which refuses to run in production |
| With a frontend | Drive the same two journeys through the login page with Playwright |

### Flow

```mermaid
sequenceDiagram
  participant T as Test
  participant A as Running API
  T->>A: Login with password
  A-->>T: MFA token only
  T->>A: MFA token and OTP code
  A-->>T: Access token and cookie
  T->>A: Open the admin list
  A-->>T: 200
  T->>A: Refresh
  A-->>T: New pair
  T->>A: Logout
  A-->>T: 204
  T->>A: Use the old tokens again
  A-->>T: 401
```

### Journey test

```js
// tests/e2e/journey.test.js
const { PASSWORD, otpCode } = require('../helpers/users');

const BASE_URL = process.env.BASE_URL ?? 'http://localhost:3000';

async function call(method, path, { body, access, cookie } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (access) headers.Authorization = `Bearer ${access}`;
  if (cookie) headers.Cookie = cookie;
  const answer = await fetch(BASE_URL + path, { method, headers, body: body && JSON.stringify(body) });
  const text = await answer.text();
  return {
    status: answer.status,
    body: text ? JSON.parse(text) : null,
    cookie: answer.headers.getSetCookie()[0]?.split(';')[0],
  };
}

test('an admin logs in with MFA, works, refreshes and logs out', async () => {
  const password = await call('POST', '/auth/login', { body: { email: 'admin@example.com', password: PASSWORD } });
  expect(password.body.accessToken).toBeUndefined();

  const otp = await call('POST', '/auth/otp', { body: { mfaToken: password.body.mfaToken, code: otpCode() } });
  expect(otp.status).toBe(200);

  const users = await call('GET', '/admin/users', { access: otp.body.accessToken });
  expect(users.body.map((user) => user.email)).toContain('staff@example.com');

  const fresh = await call('POST', '/auth/refresh', { cookie: otp.cookie });
  expect(fresh.status).toBe(200);

  expect((await call('POST', '/auth/logout', { access: fresh.body.accessToken })).status).toBe(204);
  expect((await call('GET', '/me', { access: fresh.body.accessToken })).status).toBe(401);
  expect((await call('POST', '/auth/refresh', { cookie: fresh.cookie })).status).toBe(401);
});

test('a staff member is kept out of the admin API', async () => {
  const login = await call('POST', '/auth/login', { body: { email: 'staff@example.com', password: PASSWORD } });
  expect((await call('GET', '/me', { access: login.body.accessToken })).status).toBe(200);
  expect((await call('GET', '/admin/users', { access: login.body.accessToken })).status).toBe(403);
});
```

### Smoke test after a deployment

This one is safe on production. It needs no account and changes nothing.

```js
// tests/smoke/smoke.test.js
const { BASE_URL } = process.env;

test('the API is up and its database answers', async () => {
  const answer = await fetch(`${BASE_URL}/health`);
  expect(await answer.json()).toEqual({ status: 'ok' });
});

test('protected addresses are closed', async () => {
  for (const path of ['/me', '/admin/users']) expect((await fetch(BASE_URL + path)).status).toBe(401);
});
```

### Add them to a repository

1. Set `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET` and `OTP_KEY` for a test environment.
2. Prepare it: `npm run migrate && npm run seed`.
3. Start the API and wait until `/health` answers. A fixed `sleep` makes the test fail at random.
4. Run `BASE_URL=http://localhost:3000 npm run test:e2e`.
5. Never create test users in production. Use only the smoke test there.

## Security tests

Security tests repeat known attacks on every change. They do not replace a penetration test by a person, who looks for attacks nobody listed.

### Scope and tools

| Check | Tool | Runs |
| --- | --- | --- |
| Forged tokens, guessing, access to other roles | Jest and Supertest on the real database | Every pull request |
| Unsafe code patterns | ESLint with `eslint-plugin-security` | Every pull request |
| Passwords and keys in Git | gitleaks, over the whole history | Every pull request |
| Known holes in packages | `npm audit` | Every pull request |
| Missing headers and other surface problems | OWASP ZAP baseline scan | Every staging deployment |
| Business logic and combined attacks | A person | Before launch, and after a large auth change |

### Attacks covered

| Attack | Expected defence |
| --- | --- |
| Token signed with another key, or with `none` | 401 |
| Genuine session with another user’s ID | 401, because the database checks both together |
| `role: admin` written into the token | 403, because the role is read from the database |
| MFA token used as an access token | 401, because its audience differs |
| Guessing a password or an OTP code | 429 after 5 tries in 15 minutes |
| Finding out which emails exist | Same answer and same password work for every failure |
| Redis is down | 503, because tries cannot be counted |

### Flow of a guessing attack

```mermaid
sequenceDiagram
  participant X as Attacker
  participant A as API
  participant R as Redis
  loop Tries 1 to 5
    X->>A: Wrong password
    A->>R: Add 1 to the count for this email
    A-->>X: 401
  end
  X->>A: Correct password
  A->>R: Add 1 to the count
  R-->>A: 6
  A-->>X: 429, the password is not checked
```

### Attack tests

```js
// tests/security/attacks.test.js (main cases)
const crypto = require('node:crypto');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const request = require('supertest');
const { PASSWORD, otpCode, useApi } = require('../helpers/api');

const api = useApi();

describe('forged access tokens', () => {
  let staff, admin, session;
  const options = { algorithm: 'HS256', issuer: 'auth-reference', audience: 'access', expiresIn: 60 };

  beforeEach(async () => {
    staff = await api.addUser({ email: 'staff@example.com' });
    admin = await api.addUser({ email: 'admin@example.com', role: 'admin' });
    await api.login('staff@example.com');
    session = (await api.db.query('SELECT id FROM sessions')).rows[0].id;
  });

  test('all are refused, and the genuine copy works', async () => {
    const claims = { sub: staff.id, sid: session };
    const key = api.config.JWT_SECRET;
    const send = async (token) => (await api.get('/me', token)).status;
    expect(await send(jwt.sign(claims, key, options))).toBe(200);
    expect(await send(jwt.sign(claims, crypto.randomBytes(48), options))).toBe(401);
    expect(await send(jwt.sign(claims, '', { ...options, algorithm: 'none' }))).toBe(401);
    expect(await send(jwt.sign(claims, key, { ...options, expiresIn: -1 }))).toBe(401);
    expect(await send(jwt.sign({ ...claims, sub: admin.id }, key, options))).toBe(401); // another user's ID
  });

  test('a role written into the token gives nothing', async () => {
    const token = jwt.sign({ sub: staff.id, sid: session, role: 'admin' }, api.config.JWT_SECRET, options);
    expect((await api.get('/admin/users', token)).status).toBe(403);
  });

  test('a token waiting for MFA opens nothing', async () => {
    const { body } = await api.login('admin@example.com');
    expect((await api.get('/me', body.mfaToken)).status).toBe(401);
  });
});

describe('guessing', () => {
  beforeEach(async () => {
    await api.addUser({ email: 'staff@example.com' });
    await api.addUser({ email: 'admin@example.com', role: 'admin' });
  });

  test('the sixth password try is stopped, even with the right password', async () => {
    for (let i = 0; i < 5; i += 1) expect((await api.login('staff@example.com', 'wrong')).status).toBe(401);
    expect((await api.login('staff@example.com')).status).toBe(429);
  });

  test('tries sent together are all counted', async () => {
    const tries = await Promise.all(Array.from({ length: 20 }, () => api.login('staff@example.com', 'wrong')));
    expect(tries.filter((t) => t.status === 401)).toHaveLength(5);
  });

  test('new MFA tokens do not give more OTP tries', async () => {
    const statuses = [];
    for (let i = 0; i < 6; i += 1) {
      const { mfaToken } = (await api.login('admin@example.com')).body;
      const code = otpCode(100 + i); // a real code from the wrong time
      statuses.push((await api.post('/auth/otp', { mfaToken, code })).status);
    }
    expect(statuses).toEqual([401, 401, 401, 401, 401, 429]);
  });

  test('an unknown email still costs one password check', async () => {
    const verify = jest.spyOn(argon2, 'verify');
    await api.login('nobody@example.com');
    expect(verify).toHaveBeenCalledTimes(1);
    verify.mockRestore();
  });
});

test('staff cannot use admin APIs, and nobody can without a login', async () => {
  await api.addUser({ email: 'staff@example.com' });
  const { access } = await api.login('staff@example.com');
  expect((await api.get('/admin/users', access)).status).toBe(403);
  for (const path of ['/me', '/admin/users', '/a-route-someone-forgot']) {
    expect((await request(api.server).get(path)).status).toBe(401);
  }
});

test('without Redis nobody can log in, because tries cannot be counted', async () => {
  const { createApp } = require('../../src/app');
  const redis = { multi: () => { throw new Error('down'); } };
  await api.addUser({ email: 'staff@example.com' });
  const app = createApp({ ...api, redis });
  const answer = await request(app).post('/auth/login').send({ email: 'staff@example.com', password: PASSWORD });
  expect(answer.status).toBe(503);
});
```

### Known limits of this design

- **Lockout by an attacker:** a limit per email lets someone block a user on purpose for 15 minutes. If that happens, add a CAPTCHA or count the email and the address together.
- **Behind a proxy:** set Express’s `trust proxy` to the exact proxy. Otherwise every user shares one address, or an attacker can invent addresses.
- **Two open tabs:** a strict one-use refresh token can log out a user whose two tabs refresh together. Refresh in one tab only, or allow a few seconds of reuse.

### Add them to a repository

1. Reuse the integration helpers and `globalSetup`.
2. For every new API, add one test without a login and one with the wrong role.
3. When a security bug is found, write the failing test first, then the fix.
4. Test the tests: remove one defence, run the suite, and expect a failure. This project was checked with 28 such changes, and all 28 were caught.

## CI/CD pipeline

Each stage starts only when the one before it passes, from the cheapest check to the most expensive. The same image that was tested on staging goes to production.

```mermaid
flowchart TD
  A[Pull request] --> B[Static analysis and secret scan]
  B --> C[Unit tests]
  C --> D[Integration and end-to-end tests]
  D --> E[Security tests, coverage, package audit]
  E --> F{All green?}
  F -- No --> G[Merge blocked, fix on the same branch]
  G --> A
  F -- Yes --> H[Review, then squash merge to main]
  H --> I[All stages run again on main]
  I --> J[Build one image]
  J --> K[Deploy to staging]
  K --> L{Smoke test and scan pass?}
  L -- No --> M[Stop, production is unchanged]
  L -- Yes --> N{Person approves?}
  N -- No --> M
  N -- Yes --> O[Deploy to production]
  O --> P{Smoke test passes?}
  P -- Yes --> Q[Done]
  P -- No --> R[Roll back to the last good image]
  R --> S[Alert the team, fix with a new pull request]
```

### Workflow file

The file passes the `actionlint` checker, and every test command in it was run on a Linux machine. The workflow itself has not run on GitHub yet, and neither has the Docker image build. `scripts/deploy.sh` and `scripts/rollback.sh` are placeholders that fail until you write them for your server.

```yaml
# .github/workflows/ci.yml
name: CI/CD
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

env:
  NODE_VERSION: "22"
  IMAGE: ghcr.io/${{ github.repository }}:${{ github.sha }}

jobs:
  static:
    name: Static analysis
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0 # the secret scan reads the whole history
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: npm
      - run: npm ci
      - run: npm run lint
      - name: Secret scan
        run: docker run --rm -v "$PWD:/repo" ghcr.io/gitleaks/gitleaks:v8.21.2 git /repo --redact --no-banner

  unit:
    name: Unit tests
    needs: static
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: npm
      - run: npm ci
      - run: npm run test:unit

  integration:
    name: Integration tests
    needs: unit
    runs-on: ubuntu-latest
    timeout-minutes: 15
    services: # empty, and deleted after every run
      postgres:
        image: postgres:18
        env:
          POSTGRES_DB: auth_test
          POSTGRES_HOST_AUTH_METHOD: trust
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U postgres" --health-interval 5s
          --health-timeout 5s --health-retries 10
      redis:
        image: redis:8
        ports: ["6379:6379"]
        options: >-
          --health-cmd "redis-cli ping" --health-interval 5s
          --health-timeout 5s --health-retries 10
    env:
      TEST_DATABASE_URL: postgresql://postgres@localhost:5432/auth_test
      TEST_REDIS_URL: redis://localhost:6379
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: npm
      - run: npm ci
      - run: npm run test:integration
      - name: End-to-end tests against the running API
        env:
          DATABASE_URL: postgresql://postgres@localhost:5432/auth_test
          REDIS_URL: redis://localhost:6379
          BASE_URL: http://localhost:3000
        run: |
          export JWT_SECRET=$(openssl rand -hex 48) OTP_KEY=$(openssl rand -base64 32)
          npm run migrate && npm run seed
          npm start > api.log 2>&1 &
          curl --silent --fail --retry 20 --retry-connrefused --retry-delay 1 "$BASE_URL/health"
          npm run test:e2e || { cat api.log; exit 1; }

  security:
    name: Security tests and audit
    needs: integration
    runs-on: ubuntu-latest
    timeout-minutes: 15
    services:
      postgres:
        image: postgres:18
        env:
          POSTGRES_DB: auth_test
          POSTGRES_HOST_AUTH_METHOD: trust
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U postgres" --health-interval 5s
          --health-timeout 5s --health-retries 10
      redis:
        image: redis:8
        ports: ["6379:6379"]
        options: >-
          --health-cmd "redis-cli ping" --health-interval 5s
          --health-timeout 5s --health-retries 10
    env:
      TEST_DATABASE_URL: postgresql://postgres@localhost:5432/auth_test
      TEST_REDIS_URL: redis://localhost:6379
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: npm
      - run: npm ci
      - name: Attack tests, with the coverage limit
        run: npm run test:coverage
      - name: Known holes in the packages we ship
        run: npm audit --omit=dev --audit-level=high

  build:
    name: Build image
    if: github.ref == 'refs/heads/main'
    needs: security
    runs-on: ubuntu-latest
    timeout-minutes: 15
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v4
      - name: Build once and push
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          echo "$GITHUB_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
          docker build -t "$IMAGE" .
          docker push "$IMAGE"

  staging:
    name: Deploy to staging
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 20
    environment: staging # its own secrets
    concurrency: deploy-staging
    env:
      BASE_URL: ${{ vars.BASE_URL }}
      DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: npm
      - run: npm ci
      - run: ./scripts/deploy.sh "$IMAGE"
      - run: npm run test:smoke
      - name: Dynamic scan
        run: docker run --rm ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t "$BASE_URL" -I

  production:
    name: Deploy to production
    needs: staging
    runs-on: ubuntu-latest
    timeout-minutes: 20
    environment: production # waits here for a person to approve
    concurrency: deploy-production
    env:
      BASE_URL: ${{ vars.BASE_URL }}
      DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: npm
      - run: npm ci
      - id: deploy
        run: ./scripts/deploy.sh "$IMAGE"
      - run: npm run test:smoke
      - name: Go back to the last good version
        if: failure() && steps.deploy.outcome != 'skipped'
        run: ./scripts/rollback.sh
```

The `-I` option makes ZAP report warnings without failing. Remove it once the first reports are clean.

### Secrets and environments

| Environment | Database | Keys | Who can read them |
| --- | --- | --- | --- |
| Pull request | Empty container, deleted after the run | Created during the run | Nobody; no stored secret is used |
| Staging | Its own, with made-up data | GitHub environment `staging` | Only the staging job |
| Production | Its own | GitHub environment `production` | Only the production job, after approval |

- Pull requests get no stored secrets, so code from a stranger cannot steal one. Avoid the `pull_request_target` trigger, which removes this protection.
- In **Settings → Environments → production**, add a required reviewer and allow only the `main` branch. Without the reviewer, production deploys without waiting.
- For stricter supply-chain safety, replace tags such as `@v4` with the full commit ID of the action.

### Branch rules

A red check stops nothing until a rule requires it. In **Settings → Rules → Rulesets**, create an active ruleset for the default branch:

| Rule | Value |
| --- | --- |
| Require a pull request | On; 1 approval when two or more people work on the project |
| Require status checks | `Static analysis`, `Unit tests`, `Integration tests`, `Security tests and audit` |
| Require branches to be up to date | On |
| Block force pushes and deletion | On |

### Rollback and the database

A rollback changes the code, not the database, so the old code must still work with the new tables. Split a risky change into three releases: add the new column, move the code to it, then remove the old column.

## Takeaways and checklist

Most weak auth test suites fail in one of two ways: they test a mock instead of the real rule, or they pass for the wrong reason.

### Pitfalls to avoid

| Pitfall | Why it is dangerous | Do this |
| --- | --- | --- |
| Mocking the database for session tests | SQL and lock errors stay hidden | Use a real PostgreSQL |
| Checking only that a bad token gives 401 | It may fail for another reason, such as a typo | First prove the same token is accepted without the change |
| `Promise.all` as the only race test | Requests may not overlap | Make them wait at the same point |
| Skipping tests when the database is missing | CI turns green without testing anything | Fail in CI, skip or start containers on a computer |
| Reading the role from the token | A demoted admin stays admin until it expires | Read it from the database on each request |
| Different errors for “no user” and “wrong password” | Shows which emails have an account | One answer for every failure |
| Counting tries in the API’s memory | Each copy of the API has its own count | Count in Redis or the database |
| Tests that can reach a real database | One wrong variable deletes data | Refuse names that do not end in `_test` |
| A high coverage number as proof | Code can run without being checked | Remove a defence and see if a test fails |

### Before every deployment

- [ ] All required checks are green on the exact commit being deployed
- [ ] Production has its own `JWT_SECRET` and `OTP_KEY`, and they are backed up safely
- [ ] Cookies are `HttpOnly`, `Secure` and `SameSite`, and the site uses HTTPS only
- [ ] A new API has a test without a login and a test with the wrong role
- [ ] A disabled user and a logged-out session lose access at once on staging
- [ ] The guess limit gives 429 on staging, through the real proxy
- [ ] Logs contain no password, token, OTP code or full phone number
- [ ] The migration also works with the previous version of the code
- [ ] A database backup was restored successfully at least once
- [ ] The rollback was tried on staging
- [ ] Someone receives the alert when the production smoke test fails

## Using this in the WhatsApp project

The WhatsApp backend uses Python and FastAPI, so take the methods from this handbook, not the Node.js code. It already has 298 backend tests in CI.

| Topic | This handbook | WhatsApp project |
| --- | --- | --- |
| Runner | Jest | pytest, in `apps/api/tests` |
| Requests | Supertest | A real API on a free port, called with httpx |
| Access token | `Authorization` header | HttpOnly cookie, with a CSRF token |
| Counting tries | Redis | Account lock in PostgreSQL; request limit in memory, for one API process |
| Used refresh token | Ends the login at once | Allowed for 10 seconds, so two tabs can refresh together |
| Static checks | ESLint | Ruff |
| Package audit | `npm audit` | Not added yet; `pip-audit` is the matching tool |
| Staging, production and rollback | In the workflow | Not built yet; planned with the Oracle server |
| Branch rules | Required | Not switched on yet |
