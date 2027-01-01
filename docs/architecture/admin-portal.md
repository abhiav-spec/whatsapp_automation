# Admin portal

The website for admins. It only shows and sends data: every rule is checked again by the backend.

| Page | Address | State |
| --- | --- | --- |
| Login | `/login` | Ready |
| Login code, or a recovery code | `/login/code` | Ready |
| First setup of the code, then the recovery codes | `/login/set-up` | Ready |
| Change password | `/change-password` | Ready |
| Dashboard | `/` | Ready |
| Customers, Campaigns, Approvals, Templates, Automatic replies, Follow-ups, Staff, Alerts, WhatsApp settings | In the menu | The page says that it is not built yet |

To start it, see [local setup](../guides/local-setup.md#start-the-admin-portal).

## Where the code is

| Folder | Contents |
| --- | --- |
| `packages/ui` | Colors, buttons, fields and tables. They know nothing about WhatsApp |
| `packages/api-client` | Calls the backend. The types in `generated` are made from the backend, never by hand |
| `packages/features` | Screens that the staff portal uses too, such as the login form |
| `apps/admin-portal` | Addresses, menu and the pages of admins |

After an API changed, run `bash scripts/generate-api-client.sh`. The build then shows every place that no longer fits.

## Login

```mermaid
flowchart TD
    A[Email and password] --> B{Code already set up?}
    B -- Yes --> C[6-digit code or recovery code]
    B -- No --> D[Scan the QR code, enter the code]
    D --> E[Save the recovery codes]
    C --> F{Temporary password?}
    E --> F
    F -- Yes --> G[Set a new password]
    F -- No --> H[The page that was wanted]
    G --> I[Dashboard]
```

- The login is kept in cookies that JavaScript cannot read. The CSRF token is only in memory. Nothing is saved in browser storage.
- When the access token ends, `client.ts` asks for a new one and repeats the request. Requests that fail together share one refresh, because each refresh token works only once.
- If the refresh is refused, the login page opens. A server fault does not log anybody out.
- After a logout, all loaded data is removed from memory.
- The recovery codes are shown once. The portal opens only after the box "I saved these codes" is ticked. If the page is closed before, the login is active but the codes are gone, and another admin must reset the OTP to get new ones.

## One address for portal and backend

The cookies work only when the portal and the backend have the same address. On your computer, Vite passes `/api` on to port 8000. On the server, the reverse proxy does this. So there is no setting for the API address.

The backend accepts changes only from `ADMIN_PORTAL_ORIGIN`, which is `http://localhost:5173` when blank. For this reason the portal never moves to another port by itself.

## Dashboard

The numbers come from `GET /dashboard` and are loaded again every minute. The numbers in the menu come from there too. "Not asked yet" is all customers, without those who agreed and those who said STOP.

## Tests

`npm test` runs them. The tests of `client.ts` cover errors, the CSRF token and the refresh. `portal.test.tsx` opens the whole portal with a pretend backend and uses it like a person.
