# WhatsApp marketing automation consent module

Dec 30, 2026 · Abhinav

The consent module records when and how a customer agreed to marketing messages, or said STOP. A customer without consent cannot be messaged.

**Status:** the backend is written in `apps/api/src/modules/consent`. The buttons come with the portals, and a STOP sent on WhatsApp comes with the webhooks module.

## The three APIs

All paths start with `/api/v1`. Each answers 200 with the customer’s new consent status.

| API | Who | What it does |
| --- | --- | --- |
| `POST /contacts/{id}/consent` | Admin, staff | Saves that the customer agreed |
| `POST /contacts/{id}/opt-out` | Admin, staff | Saves that the customer said STOP |
| `POST /contacts/{id}/reverse-opt-out` | Admin | Undoes a STOP after the customer agreed again |

The history of one customer is in the answer of `GET /contacts/{id}`.

## The three states

Only a customer in the state `granted` can get marketing messages. Staff can stop messages at any time, but only an admin can undo a STOP.

```mermaid
stateDiagram-v2
  [*] --> none: Customer added
  none --> granted: Agrees
  none --> opted_out: Says STOP
  granted --> granted: Agrees again
  granted --> opted_out: Says STOP
  opted_out --> granted: Admin undoes it, with a reason
```

## What is sent

| Field | Needed | Rule |
| --- | --- | --- |
| `source` | Yes | How the customer agreed or stopped, from the list below |
| `occurred_at` | No | When the customer said it, with a time zone. If it is not sent, the time is now. It cannot be in the future or before 2000 |
| `proof_note` | Sometimes | Up to 500 characters, such as “Bill 1042”. Needed for the source `other` and for undoing a STOP |

| Source | Meaning |
| --- | --- |
| `billing_form` | Agreed at billing |
| `signed_form` | Signed a paper form |
| `website` | Agreed on the website |
| `shop_visit` | Said it in the shop |
| `phone_call` | Said it on a call |
| `other` | Anything else, explained in the note |

Do not write names or phone numbers in the note.

## Rules

### Consent

- A customer who said STOP cannot get consent through this API, not even from an admin.
- Agreeing again adds a new line to the history and updates the date.

### STOP

- It works for every customer, also for one who never agreed.
- Messages that are still waiting for this customer are cancelled.
- A second STOP is not an error. It changes nothing, and the first date stays.

### Undoing a STOP

- A reason is always needed.
- The new consent must be later than the STOP. An old signed form does not cancel a newer STOP.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 401 | `not_logged_in` | No login |
| 403 | `not_allowed` | A staff member tried to undo a STOP |
| 403 | `csrf_failed` | The CSRF token is missing or wrong |
| 404 | `not_found` | The customer does not exist or was erased |
| 422 | `wrong_input` | A field is missing, wrong or not known |
| 422 | `opted_out` | The customer said STOP, so consent cannot be saved |
| 422 | `not_opted_out` | There is no STOP to undo |
| 422 | `consent_too_old` | The new consent is older than the STOP |

## Stored data

Every change adds one row to `consent_events`. The database then changes the status in `contacts` by itself, and refuses any direct change of the status.

- Rows are never edited or deleted, so the history is proof of what the customer said. When a customer is erased, only the notes are removed.
- The audit log saves `consent.granted`, `consent.opted_out` or `consent.restored` with the source, but not the note.

## Safety rules

- **All or nothing:** the event, the new status, the cancelled messages and the audit log are saved together, or not at all.
- **STOP wins:** changes to one customer are handled one after the other. If a STOP and a consent arrive at the same moment, the customer ends as opted out.

## Tests

32 backend tests were added with this module, and CI runs them on every pull request. Most are in `apps/api/tests/integration/modules/consent/test_consent.py`. They cover every rule above, and that a STOP cancels the waiting messages of this customer only.

## Code

| Path in `apps/api/src/modules/consent` | Contents |
| --- | --- |
| `router.py` | The three addresses |
| `constants/consent_sources.py` | The list of sources |
| `validations/consent_event_input.py` | The fields shared by all three APIs |
| `services` | One file per API, and `add_consent_event_service.py`, which saves the event |
| `repositories` | Add an event, read the history |
