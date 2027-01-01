# WhatsApp marketing automation webhooks module

Jan 1, 2027 · Abhinav

Through webhooks, Meta tells us what happened to our messages and what customers write back. The API only checks and saves the news. A background program does the work, so Meta never waits.

**Status:** the backend is written in `apps/api/src/modules/webhooks`. Automatic answers are explained in [auto-replies.md](auto-replies.md).

## The two APIs

Only Meta uses them. The path does not start with `/api/v1`, and there is no login.

| API | What it does |
| --- | --- |
| `GET /webhooks/whatsapp` | Setup check. Answers only if Meta knows `WEBHOOK_VERIFY_TOKEN` |
| `POST /webhooks/whatsapp` | Receives news. Accepts it only with a signature made with `META_APP_SECRET` |

## The way of an event

```mermaid
flowchart LR
  A[Meta] -- signed webhook --> B[API]
  B -- save --> C[(PostgreSQL)]
  C --> D[Dispatcher]
  D -- event ID --> E[RabbitMQ]
  E --> F[Event processor]
  F -- update --> C
```

| Program | Copies | Part in this |
| --- | --- | --- |
| The API | One or more | Checks the signature and saves each item once |
| `python -m workers.dispatcher` | Exactly one | Gives the IDs of new events to RabbitMQ |
| `python -m workers.event_processor` | One or more | Handles one event at a time, completely or not at all |

## Statuses

| News | What we do |
| --- | --- |
| `sent`, `delivered`, `read` | Move the message forward and save the time. It never goes back |
| `read` without `delivered` | Counts as delivered too, because Meta can leave that out |
| `failed` | Save the error number. Errors about payment, token, template or an opt-out have the same effect as while sending, see [messages.md](messages.md) |
| `failed` after `delivered` | Nothing |
| Any news about an `unknown` message | Corrects it. Our own ID comes back with every status, so this works without Meta's ID |
| A message that waits to be tried again was sent after all | Skipped as `already_sent`, so it does not go out twice |

## Replies

Each reply is saved with its text, its time and the campaign message it answers.

**Who wrote it:** first Meta's user ID, then the phone number, then the message that was answered. A customer with a WhatsApp username can write without a phone number, so the user ID is saved when it first appears.

## STOP

| How | Result |
| --- | --- |
| The whole reply is a STOP word, or the customer presses a button with one | Opted out, and waiting messages are skipped |
| The customer stops marketing messages inside WhatsApp | The same |
| The number is not in our list | Only its hash is saved. If it is added later, it starts as opted out |
| Neither number nor user ID is known | The admin gets an alert |
| The customer resumes inside WhatsApp | Nothing. Only an admin can undo a STOP |

STOP words are for example `stop`, `please stop`, `stop offers`, `unsubscribe`, `opt out`, `don’t message me`, `बंद करो`, `रोको` and `band karo`. The full list is in `shared/utils/stop_word_util.py`, and an admin can add more to the reply with the action `opt_out`. Capitals, punctuation and emoji do not matter. “Please don’t stop” is not a STOP, but a person looks at it.

## If something breaks

| What breaks | Result |
| --- | --- |
| Our API is down, or the database is away | Meta [sends the webhook again for up to 7 days](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/overview) |
| The same news comes twice | Saved and handled once |
| News comes in the wrong order | The result is the same |
| An event fails | Tried again. After 30 faults it waits for a person |
| Meta sends nothing for 30 minutes while messages have no status | Alert `webhook_silent` |
| A message has had no clear result for 24 hours | Alert `unknown_messages` |

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 403 | `wrong_token` | The setup check has another token |
| 403 | `wrong_signature` | Not from Meta, or `META_APP_SECRET` is wrong |
| 413 | `too_large` | More than 3 MB, which is Meta's own limit |
| 422 | `wrong_input` | The setup check is not complete |
| 429 | `too_many_requests` | More than 20 setup checks in a minute |
| 503 | `webhook_not_set_up` | One of the two settings is blank |

## Private data

- Raw events are deleted after 30 days, and at once when the customer is erased.
- Erasing a customer also empties the saved replies.
- Messages of people who are not customers are deleted after 30 days.
- Logs hold no text and no phone number.

## How to try it

Meta cannot reach `localhost`, so it needs a tunnel. The steps are in [meta-setup.md](../guides/meta-setup.md).

## Tests

125 backend tests were added with this module, and CI runs them on every pull request. They play the part of Meta with signed webhooks. One runs the whole way with a real RabbitMQ: campaign, sending, statuses and a STOP.

## Code

| Path in `apps/api/src` | Contents |
| --- | --- |
| `shared/whatsapp/signature.py` | The signature check |
| `shared/whatsapp/payload_reader.py` | Reads what Meta sends |
| `modules/webhooks/services/receive_webhook_service.py` | Checks and saves |
| `modules/webhooks/events` | One handler for each kind of news |
| `shared/utils/stop_word_util.py` | The STOP words |
| `modules/messages/services/update_status_service.py` | Moves a message forward |
