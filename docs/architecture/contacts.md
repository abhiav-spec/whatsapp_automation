# WhatsApp marketing automation contacts module

Dec 30, 2026 · Abhinav

The contacts module stores the customers and groups them with tags. It does not send messages, and it does not record permission; the consent and campaign modules do that.

**Status:** the backend is written in `apps/api/src/modules/contacts` and `apps/api/src/modules/tags`. The customer pages come with the portals.

## The eight APIs

All paths start with `/api/v1`. Every API needs a login, and staff see all customers.

| API | Who | What it does | Answer |
| --- | --- | --- | --- |
| `POST /contacts` | Admin, staff | Adds one customer | 201, the customer |
| `GET /contacts` | Admin, staff | Searches and filters, page by page | 200, one page |
| `GET /contacts/{id}` | Admin, staff | Shows one customer with consent history | 200, the customer |
| `PATCH /contacts/{id}` | Admin, staff | Changes the name or tags | 200, the changed customer |
| `GET /contacts/export` | Admin | Downloads the list | 200, a CSV file |
| `DELETE /contacts/{id}` | Admin | Erases the personal data for good | 204, nothing |
| `POST /tags` | Admin, staff | Creates a tag | 201, the tag |
| `GET /tags` | Admin, staff | Lists tags with their number of customers | 200, all tags |

## Adding a customer

A new customer has no consent, so they cannot get marketing messages yet. A person who said STOP stays opted out, even if their data was erased before.

```mermaid
flowchart TD
  A[Phone, name and tags] --> B{Indian mobile number?}
  B -- No --> X[422, nothing saved]
  B -- Yes --> C[Save it in one form, 91 and 10 digits]
  C --> D{Do all tags exist?}
  D -- No --> X
  D -- Yes --> E{Number already saved?}
  E -- Yes --> X
  E -- No --> F{Did this person say STOP before being erased?}
  F -- Yes --> G[Saved as opted out]
  F -- No --> H[Saved without consent]
```

### How numbers are cleaned

Spaces, dashes, dots, brackets and invisible characters are removed. A leading 0 is removed too, and 91 is added.

| Typed | Saved |
| --- | --- |
| `98765 43210` | `919876543210` |
| `+91 98765-43210` | `919876543210` |
| `09876543210` | `919876543210` |
| `12345` | Refused |
| `+1 415 555 0100` | Refused, because it is not an Indian number |

Indian mobile numbers have 10 digits and start with 6, 7, 8 or 9. A number that starts with `+` or `00` must have the country code 91.

## Rules of each API

### Find customers

| Filter | Values |
| --- | --- |
| `search` | Part of a name or number |
| `tag_id` | One tag |
| `consent_status` | `none`, `granted` or `opted_out` |
| `page`, `page_size` | From page 1; 25 customers a page, at most 100 |

The newest customers come first. Erased customers are never shown.

### Open one customer

- The answer has the tags and the latest 50 consent events, newest first.
- Each event shows how the customer agreed or stopped, and who recorded it.

### Change a customer

- `tag_ids` replaces all tags, up to 20. A field that is not sent stays as it is.
- Sending `null` as the name removes it.
- The number cannot be changed, because consent belongs to that number. Add a new customer for a new number.

### Export

- The file uses the same filters as the list, without pages. Times are in Indian time.
- Text that Excel could run as a formula gets a `'` in front.
- The audit log saves who exported and how many customers.

### Tags

- A name has 1 to 50 characters. `VIP` and `vip` are the same tag.

## Erasing a customer

Erasing cannot be undone. Campaign totals stay correct, but nothing in them points to the person any more.

```mermaid
flowchart TD
  A[Admin erases a customer] --> B{Did the customer say STOP?}
  B -- Yes --> C[Keep a scrambled form of the number]
  B -- No --> D[Keep nothing of the number]
  C --> E[Cancel waiting messages]
  D --> E
  E --> F[Delete name, number, message texts, replies and tags]
  F --> G[Write the audit log]
```

The scrambled form is a hash made with `PHONE_HASH_SECRET`. It cannot be turned back into the number without that key.

**Never change `PHONE_HASH_SECRET` once there are real customers.** With a new key, erased people who said STOP are not recognised any more.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 401 | `not_logged_in` | No login |
| 403 | `not_allowed` | A staff member tried to export or erase |
| 403 | `csrf_failed` | The CSRF token is missing or wrong |
| 404 | `not_found` | The customer does not exist or was erased |
| 422 | `wrong_input` | A field is missing, wrong or not known, such as a wrong number |
| 422 | `contact_exists` | A customer with this number is already saved |
| 422 | `unknown_tag` | One of the tags does not exist |
| 422 | `tag_exists` | A tag with this name exists |

## Stored data

| Table | What it stores |
| --- | --- |
| `contacts` | Name, number, hash of the number, consent status, who added it |
| `tags`, `contact_tags` | Tags, and which customer has which tag |
| `consent_events` | Consent history; this module only reads it |
| `suppressed_phones` | Hashes of erased people who had said STOP |

| Action in the audit log | Saved when |
| --- | --- |
| `contact.created` | A customer is added |
| `contact.updated` | The name or tags really changed |
| `contact.exported` | An admin downloaded the list |
| `contact.erase` | An admin erased a customer |
| `tag.created` | A tag is created |

The audit log never holds a name or number.

## Safety rules

- **All or nothing:** the customer, the tags and the audit log entry are saved together, or not at all.
- **One number, one customer:** the database refuses a second one, even when two people add it at the same moment.
- **Consent cannot be set here:** this module has no field for it, and the database refuses a direct change.
- **Logs:** numbers show only their last 4 digits, and searches are not written to the logs.

## Tests

109 backend tests cover customers, tags and phone numbers, and CI runs them on every pull request. They are in `apps/api/tests`.

| Test file | What it proves |
| --- | --- |
| `contacts/test_access.py` | Who may use each API |
| `contacts/test_create_contact.py` | Clean numbers, no duplicates, no consent at the start |
| `contacts/test_find_contacts.py` | Search, filters, pages, consent history, export |
| `contacts/test_change_contact.py` | Name, tags, erasing, STOP after erasing |
| `tags/test_tags.py` | Create and list tags |
| `shared/test_phone_and_csv.py` | Number cleaning, safe CSV files, safe logs |

With 70,000 made-up customers, a search took under 0.1 seconds and an export 2.3 seconds on a test machine.

## Code

| Path in `apps/api/src` | Contents |
| --- | --- |
| `modules/contacts` | The six customer APIs, one file per layer |
| `modules/tags` | The two tag APIs, and a check other modules use |
| `modules/consent` | Consent and its history, explained in [consent.md](consent.md) |
| `shared/utils/phone_util.py` | Number cleaning |
| `shared/utils/csv_util.py` | Safe CSV files |
