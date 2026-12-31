# WhatsApp marketing automation WhatsApp account module

Dec 31, 2026 · Abhinav

The WhatsApp account module checks our number with Meta every hour, saves its daily limit and quality, and stops all sending after a serious error. It does not send messages.

**Status:** the backend is written in `apps/api/src/modules/whatsapp_account`. The settings page comes with the Admin portal. The campaigns module will read the limit and the pause before it sends.

## The two APIs

Both paths start with `/api/v1`, are for admins only, and give the same answer.

| API | What it does |
| --- | --- |
| `GET /settings/whatsapp` | Shows the saved values. It never waits for Meta |
| `POST /settings/whatsapp/resume` | Asks Meta first, then starts sending again |

| Field in the answer | Meaning |
| --- | --- |
| `connection` | See the next table |
| `missing_settings` | Names of blank settings in `.env`, never their values |
| `check_error` | Why the last check failed, such as `no_answer` or `token_expired` |
| `checked_at` | The last check that worked |
| `display_phone`, `number_status`, `quality_rating` | As Meta sends them, for example `CONNECTED` and `GREEN` |
| `daily_limit`, `is_unlimited` | How many different customers can be messaged in 24 hours |
| `sending_paused`, `pause_reason`, `paused_at` | If, why and since when sending is stopped |

| `connection` | Meaning |
| --- | --- |
| `not_set_up` | A setting is missing |
| `not_checked` | No check has run yet |
| `working` | The last check worked |
| `old` | No check worked for 2 hours, so the hourly check has probably stopped |
| `failing` | The last check failed |

## The hourly check

```mermaid
flowchart TD
  A[Every hour] --> B{What does Meta say?}
  B -- Good answer --> C[Save limit and quality]
  B -- No answer --> D[Keep the last values and try again in 5 minutes]
  B -- Error --> E{Would every message fail?}
  E -- No --> D
  E -- Yes --> F[Stop all sending and alert the admin]
```

If Meta sends no usable limit, the saved one stays. A new number starts at 250.

## The emergency stop

| Reason | Meta errors | What to do |
| --- | --- | --- |
| `token_expired` | 0, 190 | Put a new token in `.env` and restart |
| `payment_problem` | 131042 | Fix the payment in Meta |
| `account_restricted` | 368, 131031 | Read Meta's message in WhatsApp Manager |
| `number_restricted` | 131048 | Too many people blocked or reported us. Improve the messages first |

- The admin gets one alert for each reason, and the audit log saves it.
- A good check does **not** start sending again. An admin must do that.
- If a new problem comes up while the admin starts sending, sending stays stopped.
- The question to Meta is about the number only. It cannot show whether a payment problem is solved. If it is not, the next message that fails stops sending again.

The meanings come from [Meta's error code list](https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes).

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 401 | `not_logged_in` | No login |
| 403 | `not_allowed` | Not an admin |
| 403 | `csrf_failed` | The CSRF token is missing or wrong |
| 422 | `whatsapp_not_set_up` | A WhatsApp setting is missing |
| 422 | `still_blocked` | Meta still refuses. Fix the problem first |
| 422 | `paused_again` | A new problem came up at the same moment |
| 429 | `too_many_requests` | More than 10 tries in a minute |
| 503 | `whatsapp_no_answer` | Meta did not answer. Try again |

## Safety rules

- **Token:** it stays in `.env` and is sent only to Meta. It is never shown, logged or saved in the database.
- **Meta's error text** can hold private details, so only the error number is logged.
- **No long waits:** a question to Meta ends after 10 seconds without an answer, and no database lock is held meanwhile.

## How to run it

The four settings are explained in [meta-setup.md](../guides/meta-setup.md). In `apps/api`:

| Command | Use |
| --- | --- |
| `python -m alembic upgrade head` | Adds the new columns. Needed once |
| `python -m core.cli check-whatsapp` | Checks the settings with Meta now |
| `python -m workers.dispatcher` | Runs the hourly check and the daily copy of the templates. Keep it running beside the API |

## Tests

68 backend tests were added with this module, and CI runs them on every pull request. They use a pretend Meta server in `apps/api/tests/fake_meta`, so they never contact Meta.

## Code

| Path in `apps/api/src` | Contents |
| --- | --- |
| `shared/whatsapp/client.py` | The only code that calls Meta |
| `shared/whatsapp/error_codes.py` | Which errors stop all sending |
| `modules/whatsapp_account/services/refresh_account_service.py` | Saves Meta's answer |
| `modules/whatsapp_account/services/emergency_pause_service.py` | Stops all sending. The campaigns module will use it too |
| `modules/whatsapp_account/services/resume_sending_service.py` | Starts sending again |
| `modules/whatsapp_account/jobs/refresh_account_job.py` | One run of the check |
| `workers/dispatcher.py` | Repeats this job and the others |
