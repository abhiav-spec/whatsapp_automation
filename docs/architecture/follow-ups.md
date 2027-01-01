# WhatsApp marketing automation follow_ups module

Jan 1, 2027 · Abhinav

A follow-up is a task for a person: this customer needs a phone call. The module sends nothing to customers. The [auto_replies module](auto-replies.md) opens follow-ups. Here, staff see and close them.

**Status:** the backend is written in `apps/api/src/modules/follow_ups`.

## The two APIs

| API | Who | What it does |
| --- | --- | --- |
| `GET /follow-ups` | Admins: all. Staff: only their own | Lists follow-ups, 25 on a page |
| `POST /follow-ups/{id}/close` | The same | Closes one. The note is required |

| Filter of the list | Meaning |
| --- | --- |
| `status` | `open` (default) or `closed` |
| `assigned_to` | For admins: the ID of a staff member, or `nobody` for those that an admin must pick up |
| `page`, `page_size` | At most 100 on a page |

Open follow-ups start with the customer who waits longest. Closed ones start with the newest.

Each one shows the customer’s name, number and consent, the reason, and the customer’s last 10 messages with our replies. A closed follow-up shows only messages from before it was closed.

To close one, send a note of up to 500 characters:

```json
{ "note": "Wants 2 pieces, comes on Sunday" }
```

## What closing does

- Automatic replies start again for this customer.
- The note and the person who closed it are saved. They cannot be changed.
- The activity log saves who closed it, but not the note.

The reasons are explained in [auto-replies.md](auto-replies.md#follow-ups). For `may_be_stop`, ask the customer. If they want no more offers, save the opt-out on the customer as well, because closing does not do that.

## Who gets it

It belongs to the staff member whose campaign the customer answered. If there is none, only admins see it. In version 1 it cannot be given to somebody else, but an admin can close every follow-up. This matters when a staff account is disabled.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 404 | `not_found` | It does not exist, or it belongs to somebody else |
| 422 | `already_closed` | Somebody closed it before |
| 422 | `wrong_input` | The note is empty or too long, or a filter is wrong |

## Private data

Erasing a customer closes the follow-up, empties the messages and replaces the note.

## Tests

10 backend tests were added with this module. One goes the whole way: the customer writes CALL ME, staff close the follow-up, and the automatic replies start again.
