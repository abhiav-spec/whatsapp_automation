# WhatsApp marketing automation alerts module

Jan 1, 2027 · Abhinav

Shows problems that an admin must look at. Other modules open the alerts.

**Status:** the backend is written in `apps/api/src/modules/alerts`. Alerts are shown in the Admin portal. Version 1 sends no email or SMS about them.

## The two APIs

Only admins can use them.

| API | What it does |
| --- | --- |
| `GET /alerts` | Open problems, the newest first. `resolved=true` shows the solved ones |
| `POST /alerts/{id}/resolve` | Marks one as solved |

## Kinds of alerts

| Key | Problem | What to do |
| --- | --- | --- |
| `token_expired` | The WhatsApp access token no longer works. All sending stopped | Put a new token in `.env`, then resume |
| `payment_problem` | Meta reports a payment problem. All sending stopped | Fix the payment at Meta, then resume |
| `account_restricted`, `number_restricted` | Meta restricted us. All sending stopped | Read the reason in WhatsApp Manager |
| `campaign:<id>` | One campaign was paused, because of its template or an unknown error | Look at the template, then resume the campaign |
| `webhook_silent` | Meta has sent no news for 30 minutes while messages went out | Check the webhook, because a STOP would be missed |
| `unknown_messages` | Messages without a clear result after 24 hours | Look at the report. They are not sent again |
| `failed_tasks` | Background work failed 5 times | Look at the logs |
| `stop_from_unknown_person` | Somebody we cannot identify wrote STOP | Look in WhatsApp Manager |
| `call_without_number` | Somebody without a visible number asked for a call | They must write their number |
| `otp_locked:<id>` | Wrong OTP codes for an admin account | Ask that admin, and change the password |
| `refresh_reused:<id>` | The token of a login was used twice | It may have been copied. Ask that person |

## Rules

- A problem has only one open alert, however often it happens. After it is solved, the same problem opens a new one.
- While sending is paused, the alerts about the token, payment or a restriction cannot be resolved. Use `POST /settings/whatsapp/resume`. It checks with Meta, starts sending and closes these alerts itself.
- The activity log saves who solved it.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 404 | `not_found` | This alert does not exist |
| 422 | `already_resolved` | It is solved already |
| 422 | `sending_still_paused` | Start sending again first |

## Tests

4 backend tests were added with this module.
