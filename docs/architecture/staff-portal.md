# Staff portal

The website for staff. It looks and works like the [Admin portal](admin-portal.md), but shows only what staff may do.

| Page | Address | What staff can do |
| --- | --- | --- |
| Login | `/login` | Email and password. Staff do not use a 6-digit code |
| Change password | `/change-password` | Needed at the first login |
| Dashboard | `/` | Results of their own campaigns, and all customer totals |
| Customers | `/customers` | Search, filter, add |
| One customer | `/customers/:id` | Change name and tags, save consent or a STOP |
| Upload | `/customers/upload` | Excel or CSV, download the rejected rows |
| Campaigns | `/campaigns` | Only their own |
| New campaign, one campaign | `/campaigns/new`, `/campaigns/:id` | Write, test, confirm, plan, pause, go on, cancel |
| Report | `/campaigns/:id/report` | Results, problems, cost, CSV |
| Templates | `/templates` | Only look |
| Follow-ups | `/follow-ups` | Only their own |

## What staff do not get

| Not possible | What the page shows instead |
| --- | --- |
| Download all customers, or erase one | No button |
| Undo a STOP | "Ask an admin to undo the STOP" |
| Approve a campaign | "Nothing is sent until an admin approves this campaign" |
| Copy templates from Meta | "Ask an admin to copy them from Meta" |
| Start sending again after an emergency stop | A message that an admin must do it |
| Approvals, Automatic replies, Staff, Alerts, WhatsApp settings | These pages do not exist here |

The portal only hides these things. The backend refuses them too, so nobody gets more by changing the page in the browser.

## Where the code is

The pages that both portals have are in `packages/features/src/pages`. They ask `useIsAdmin()` what to show. So a fix in one page works in both portals. The staff portal itself has only its login page, menu and addresses.

A staff account cannot log in to the Admin portal, and an admin cannot log in here. Each portal has its own cookies, so both can be open in one browser.

## Tests

`apps/staff-portal/src/staff.test.tsx` checks what is different for staff: the login, the menu, hidden buttons, and that the portal never asks the backend for something that only admins may see. The shared pages are tested with the Admin portal.
