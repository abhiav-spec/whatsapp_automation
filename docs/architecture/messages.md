# WhatsApp marketing automation messages module

Dec 31, 2026 · Abhinav

The messages module takes the messages that the campaigns module has queued and sends them on WhatsApp. Each one is sent at most once. If nobody can know whether Meta received a message, it is marked `unknown` and never sent again.

**Status:** the backend is written in `apps/api/src/modules/messages`. It has no API, only background programs. Delivered and read statuses come with the webhooks module.

## The two programs

| Program | Copies | What it does |
| --- | --- | --- |
| `python -m workers.dispatcher` | Exactly one | Chooses 5 messages a second and puts their IDs in RabbitMQ. Also runs the other background jobs |
| `python -m workers.sender` | One or more | Takes an ID, checks everything again and sends the message |

PostgreSQL keeps every message. RabbitMQ holds only IDs, so nothing is lost if it stops.

```mermaid
flowchart LR
  A[(PostgreSQL)] --> B[Dispatcher]
  B -- message ID --> C[RabbitMQ]
  C --> D[Sender]
  D -- checks again --> A
  D -- template --> E[Meta]
```

## Which messages go out

The dispatcher takes messages of campaigns that are `sending`, and test messages first. It waits when:

- the emergency stop is on
- Meta's daily limit is reached. The limit counts customers in 24 hours, not messages, and includes those on their way.

A task that got lost is given out again after 10 minutes. A test message is not sent if it is more than 1 hour old.

## Checks just before sending

| Check | If it fails |
| --- | --- |
| The message is still queued | Nothing happens. This stops double sending |
| The customer has consent and is not erased | Skipped: `opted_out` or `contact_erased` |
| No emergency stop | Waits |
| The campaign is sending | Waits if paused. Skipped if cancelled: `campaign_cancelled` |
| Fewer than 2 messages in 7 days | Skipped: `weekly_limit` |
| The template is approved and its text is the confirmed one | The campaign is paused: `template_problem` or `template_changed` |

Two messages to one customer wait for each other, so the 7-day limit also holds with several senders.

## What happens after sending

```mermaid
stateDiagram-v2
  queued --> sending: All checks passed
  queued --> skipped: A check failed
  sending --> accepted: Meta took it
  sending --> queued: Meta clearly did not take it
  sending --> failed: Refused for this customer
  sending --> unknown: No clear answer
```

| Meta's answer | Codes | What we do |
| --- | --- | --- |
| Accepted | | Save Meta's message ID |
| No connection | | Try again after 1 minute |
| No clear answer | | `unknown`, never sent again |
| Too fast | 4, 80007, 130429, 131056 | Try up to 5 times, after 1, 5, 15 and 60 minutes |
| Fault at Meta | 2, 131000, 131016 | Try up to 3 times, after 1 and 5 minutes |
| This customer cannot get it | 130403, 130472, 131021, 131026, 131030, 131047, 131049, 132005, 132012 | `failed` |
| The customer stopped marketing | 131050 | `failed`, and the STOP is saved |
| Template problem | 132000, 132001, 132007, 132015, 132016 | Pause the campaign. The message waits |
| Token, payment or account problem | 0, 190, 368, 131031, 131042, 131048 | Stop all sending. The message waits |
| Any other error | | `failed`, and the campaign is paused. A person must look before the next message is tried |

A refused **test** message only fails. It never pauses the campaign. The meanings come from [Meta's error code list](https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes).

## If something breaks

| What breaks | Result |
| --- | --- |
| A sender stops before asking Meta | RabbitMQ gives the task to another sender, or the dispatcher gives it out again |
| A sender stops while Meta answers | The message stays `sending`, and becomes `unknown` after 5 minutes |
| RabbitMQ stops | Messages wait in PostgreSQL. Both programs connect again by themselves |
| The database is away for a moment | The task comes back and is tried again |
| A task fails again and again | It moves to the queue `tasks.failed`, and the admin gets an alert |

## Private data

- RabbitMQ gets only the message ID, never a name, number or text.
- Logs hold the message ID and Meta's error number, never Meta's text, the token or the RabbitMQ password.
- Meta's message ID can contain the phone number. It is not saved if the customer was erased meanwhile.

## How to run it

See [local-setup.md](../guides/local-setup.md). `RABBITMQ_URL` in `apps/api/.env` is new. Without it the dispatcher runs its other jobs and sends nothing.

## Tests

73 backend tests were added with this module, and CI runs them on every pull request with a real RabbitMQ and a pretend Meta server.

One larger test was run by hand on Dec 31, 2026: 10,000 messages to the pretend server, faster than in real use. Meanwhile senders and the dispatcher were killed, RabbitMQ was restarted and every database connection was cut.

| Result | Messages |
| --- | --- |
| Accepted | 9,988 |
| No clear result, not sent again | 12 |
| Sent twice | 0 |

## Code

| Path in `apps/api/src` | Contents |
| --- | --- |
| `modules/messages/services/check_message_service.py` | The checks just before sending |
| `modules/messages/services/send_message_service.py` | Sends one message once |
| `modules/messages/services/save_result_service.py` | Saves Meta's answer |
| `modules/messages/services/daily_limit_service.py` | Meta's limit for 24 hours |
| `modules/messages/jobs/publish_messages_job.py` | The dispatcher's choice |
| `shared/queue` | The only code that talks to RabbitMQ |
