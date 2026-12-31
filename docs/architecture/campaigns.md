# WhatsApp marketing automation campaigns module

Dec 31, 2026 · Abhinav

A campaign sends one approved template to chosen customers. This module prepares the messages and puts them in a queue. The [messages module](messages.md) sends them.

**Status:** the backend is written in `apps/api/src/modules/campaigns`. The campaign pages come with the portals.

## The eleven APIs

All paths start with `/api/v1/campaigns`. Staff can use only their own campaigns; for them, another one answers 404. Admins can use all.

| API | Who | What it does |
| --- | --- | --- |
| `POST /` | Admin, staff | Saves a draft |
| `GET /` | Admin, staff | Lists campaigns, with `search`, `status` and `created_by` |
| `GET /{id}` | Admin, staff | One campaign and its number of messages in each status |
| `PATCH /{id}` | Admin, staff | Changes a draft |
| `GET /{id}/preview` | Admin, staff | Who gets it, a sample and the cost |
| `POST /{id}/test` | Admin, staff | Queues one test message |
| `POST /{id}/confirm` | Admin, staff | Sends now, or at `scheduled_at` |
| `POST /{id}/approve` | Admin | Approves, if approval is switched on |
| `POST /{id}/pause` | Admin, staff | Stops for now |
| `POST /{id}/resume` | Admin, staff | Goes on |
| `POST /{id}/cancel` | Admin, staff | Stops for good |

## The states

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> pending_approval: Confirm, approval is on
  draft --> scheduled: Confirm for later
  draft --> sending: Confirm now
  pending_approval --> scheduled: Approve
  pending_approval --> sending: Approve
  scheduled --> sending: Its time comes
  scheduled --> paused: Pause
  sending --> paused: Pause
  paused --> scheduled: Resume before its time
  paused --> sending: Resume
  sending --> completed: No message is waiting
```

Every state except `completed` can also go to `cancelled`.

## A draft

```json
{
  "name": "Diwali offer",
  "template_id": "…",
  "variables": {
    "1": { "use": "customer_name", "text": "friend" },
    "2": { "use": "text", "text": "20%" }
  },
  "audience": { "tag_ids": ["…"], "match": "any" }
}
```

- **Variables:** `customer_name` puts in the name. A customer without a name gets the `text`, here “friend”.
- **Audience:** customers with `any` or `all` of the tags, or `"all_customers": true`. An empty audience never means everybody.

## Who gets the message

A customer is left out if one of these is true:

- There is no consent, or the customer said STOP.
- The customer already got 2 campaign messages in the 7 days before the sending time. Failed and test messages do not count.

The customers and the text are fixed when the campaign is confirmed. A STOP after that still skips the waiting message.

## Preview

| Field | Meaning |
| --- | --- |
| `customers`, `eligible`, `blocked` | How many were chosen, how many get it, and why the others do not |
| `sample` | The message for the first customer |
| `estimated_cost` | Rupees with 18% GST, at the marketing price |
| `days_needed` | Days to send all, because of Meta’s daily limit |
| `can_confirm`, `problems` | `template_problem`, `missing_variables`, `no_audience` or `no_customers` |

## Test messages

The number must belong to a saved customer with consent, for example your own. A campaign can have 10 tests, so that tests are not used to message customers.

## Approval

With `REQUIRE_ADMIN_APPROVAL=true`, a campaign confirmed by staff waits for an admin. A campaign confirmed by an admin is approved at once. An admin says no by cancelling it.

## Settings

| Setting in `.env` | When blank |
| --- | --- |
| `MARKETING_RATE_INR` | 0.8631 rupees for one message, before GST |
| `MAX_MARKETING_PER_7_DAYS` | 2 for one customer |
| `REQUIRE_ADMIN_APPROVAL` | Off |

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 401 | `not_logged_in` | No login |
| 403 | `not_allowed` | A staff member tried to approve |
| 403 | `csrf_failed` | The CSRF token is missing or wrong |
| 404 | `not_found` | It does not exist, or belongs to someone else |
| 422 | `wrong_input` | A field is missing, wrong or not known |
| 422 | `wrong_status` | Not possible in this state, such as changing a campaign that is sending |
| 422 | `unknown_template`, `unknown_tag` | It does not exist |
| 422 | `template_problem` | Meta does not allow this template now, or it is not supported |
| 422 | `missing_variables`, `no_audience`, `no_customers` | The draft is not ready |
| 422 | `template_changed` | The template was changed at Meta after confirming. Cancel the campaign and make a new one |
| 422 | `no_consent`, `too_many_tests` | The test message was refused |

## Safety rules

- **All or nothing:** all messages of a campaign are saved together, or none.
- **Two clicks on confirm:** the second is refused, so each customer gets one message.
- **STOP at the same moment:** the STOP wins.
- **Template paused by Meta:** a scheduled campaign does not start. It is paused, and the admin gets an alert.
- **Cancel:** a message that is already on its way cannot be called back.

## Background jobs

`python -m workers.dispatcher` runs both every minute.

| Job | What it does |
| --- | --- |
| `start_scheduled_campaigns_job` | Starts campaigns when their time comes |
| `complete_campaigns_job` | Marks a campaign as completed when no message is waiting |

## Not in version 1

Pictures, videos and documents in the header, and variables in the header or in a button.

## Tests

55 backend tests were added with this module, and CI runs them on every pull request.

## Code

| Path in `apps/api/src/modules` | Contents |
| --- | --- |
| `campaigns/services` | One file for each API, and what they share |
| `campaigns/validations/campaign_input.py` | Variables and audience |
| `messages/services/queue_messages_service.py` | Puts messages into the queue |
| `messages/services/weekly_limit_service.py` | The limit per customer |
| `contacts/services/audience_service.py` | Finds the customers |
