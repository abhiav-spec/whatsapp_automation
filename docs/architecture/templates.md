# WhatsApp marketing automation templates module

Dec 31, 2026 · Abhinav

The templates module copies the message templates from Meta into our database, and shows staff which ones a campaign can use. Templates are written and approved at Meta, not here.

**Status:** the backend is written in `apps/api/src/modules/templates`. The template page comes with the portals, and sending comes with the campaigns module.

## The two APIs

Both paths start with `/api/v1`.

| API | Who | What it does |
| --- | --- | --- |
| `POST /templates/sync` | Admin | Copies all templates from Meta now |
| `GET /templates` | Admin, staff | Lists the saved templates. It never waits for Meta |

The background program (`python -m workers.dispatcher`) also copies them once a day. If that fails, it tries again after an hour.

## How a sync works

```mermaid
flowchart TD
  A[Admin or daily job] --> B[Read every page from Meta]
  B -- Something fails --> X[Change nothing]
  B -- Complete list --> C{Template already saved?}
  C -- No --> D[Add it]
  C -- Yes --> E[Update it]
  D --> F[Mark saved templates that Meta no longer has as DELETED]
  E --> F
```

- A template is recognised by its **name and language**.
- A row is never deleted, because old campaigns still need it. `DELETED` templates are not in any list.
- If Meta has two with the same name and language, the approved one counts.

The answer has five counts: `total`, `approved`, `added`, `changed` and `removed`.

## The list

| Filter | Meaning |
| --- | --- |
| `search` | Part of the name or the text |
| `include_unapproved` | Also show templates that are waiting, rejected or paused. Off at first |
| `page`, `page_size` | 25 on a page, at most 100 |

Each template has its name, language, category, status, header, body, footer, button texts and these fields:

| Field | Meaning |
| --- | --- |
| `variables` | The gaps in the body, such as `["1", "2"]` for “Hi {{1}}, get {{2}} off” |
| `can_use` | A campaign can use this template |
| `problem` | Why not, from the next table |

| `problem` | Meaning |
| --- | --- |
| `not_approved` | Meta has not approved it, or has paused or disabled it |
| `login_code` | It is only for login codes |
| `header_needs_file` | The header is a picture, video, document or place |
| `header_variable` | The header has a variable |
| `button_variable` | The address of a button has a variable |
| `not_supported` | It has another part, such as a carousel or a copy-code button |

In version 1, a campaign fills in only the variables of the body. A normal text header, a footer, quick replies, links and call buttons work. **Templates with a picture do not work yet.**

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 401 | `not_logged_in` | No login |
| 403 | `not_allowed` | A staff member tried to sync |
| 403 | `csrf_failed` | The CSRF token is missing or wrong |
| 422 | `wrong_input` | A filter is wrong or not known |
| 422 | `whatsapp_not_set_up` | A WhatsApp setting is missing |
| 422 | `whatsapp_refused` | Meta refused, for example because the token expired. See the [settings page](whatsapp-account.md) |
| 429 | `too_many_requests` | More than 10 syncs in a minute |
| 503 | `whatsapp_no_answer` | Meta did not answer, or sent an incomplete list |

## Safety rules

- **All or nothing:** half a list from Meta never removes a template.
- **Two syncs at once:** they are saved one after the other.
- **Next page:** Meta sends a complete address for it. We use only its page mark, so the token cannot go to another server.
- **Audit log:** a sync by an admin is saved as `template.synced` with the counts.

## Tests

55 backend tests were added with this module, and CI runs them on every pull request. They use the pretend Meta server and never contact Meta.

## Code

| Path in `apps/api/src/modules/templates` | Contents |
| --- | --- |
| `services/sync_templates_service.py` | Saves the list from Meta |
| `utils/template_parts_util.py` | Decides if a campaign can use a template |
| `utils/template_variables_util.py` | Finds the variables |
| `jobs/sync_templates_job.py` | One run of the daily copy |
