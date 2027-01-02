# Admin portal

The website for admins. It only shows and sends data: every rule is checked again by the backend.

| Page | Address | What an admin can do |
| --- | --- | --- |
| Login, login code, change password | `/login`, `/login/code`, `/login/set-up`, `/change-password` | See [Login](#login) |
| Dashboard | `/` | Totals, and what needs attention |
| Customers | `/customers` | Search, filter, add, download as CSV |
| One customer | `/customers/:id` | Change name and tags, save consent or a STOP, undo a STOP, erase |
| Upload | `/customers/upload` | Excel or CSV, totals, download the rejected rows |
| Campaigns | `/campaigns` | Search and filter all campaigns |
| New campaign, one campaign | `/campaigns/new`, `/campaigns/:id` | Write, test, confirm, plan, pause, go on, cancel |
| Report | `/campaigns/:id/report` | Results, problems, cost, CSV |
| Approvals | `/approvals` | Approve, or say no and cancel |
| Templates | `/templates` | See them, copy them from Meta |
| Automatic replies | `/auto-replies` | Add, change, switch on or off |
| Follow-ups | `/follow-ups` | Read the chat, close with a note |
| Staff | `/staff` | Create accounts, new password, reset OTP, disable |
| Activity | `/staff/:id` | What one person did |
| Alerts | `/alerts` | Open the place of the problem, mark as solved |
| WhatsApp settings | `/settings` | Connection, start again after an emergency stop |

To start it, see [local setup](../guides/local-setup.md#start-the-admin-portal).

## Where the code is

| Folder | Contents |
| --- | --- |
| `packages/ui` | Colors, buttons, fields and tables. They know nothing about WhatsApp |
| `packages/api-client` | Calls the backend. The types in `generated` are made from the backend, never by hand |
| `packages/features` | Everything that both portals use: login, menu, and pages such as Customers and Campaigns |
| `apps/admin-portal` | The pages that only admins have, their menu and addresses |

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

## How the pages work

- **Filters and page numbers are in the address.** Back, reload and a copied link show the same list.
- **After every change, the page loads its data again**, so no number is old.
- **Everything that cannot be undone asks first**: sending, cancelling, erasing, disabling.
- **Times are always Indian times**, also on a computer with another time zone.
- **A page is loaded when it is opened for the first time**, so the login stays fast.

### Sending a campaign

1. Choose a name, a template, what fills its gaps, and the customers. The message is shown while you write.
2. "Save and check" saves the draft. The backend counts who can get it, and the cost.
3. "Send a test message" sends it to your own number, which must be saved as a customer who agreed.
4. "Confirm and send" asks once more, and lets you choose now or a later time. It works only while nothing is unsaved, so you confirm exactly what you saw.

## Tests

`npm test` runs them. The tests of `client.ts` cover errors, the CSRF token and the refresh. `login.test.tsx` and `pages.test.tsx` open the whole portal with a pretend backend and use it like a person. Its answers are in `packages/features/src/testing.tsx`.
