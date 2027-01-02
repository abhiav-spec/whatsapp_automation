# WhatsApp marketing automation imports module

Dec 31, 2026 · Abhinav

The imports module adds many customers at once from an Excel or CSV file. Good rows are saved, and bad rows are listed with a reason.

**Status:** the backend is written in `apps/api/src/modules/imports`. The upload page is in the [Admin portal](admin-portal.md).

## The three APIs

All paths start with `/api/v1`. Staff see only their own uploads, admins see all.

| API | What it does | Answer |
| --- | --- | --- |
| `POST /contacts/import` | Takes the file and starts reading it | 202, with the ID of the upload |
| `GET /imports/{id}` | Shows the status and totals | 200 |
| `GET /imports/{id}/rejections` | Downloads the bad rows with reasons | 200, a CSV file |

## How an upload works

A wrong file is refused at once. The rows are read in the background, so nobody waits for the answer.

```mermaid
sequenceDiagram
  participant S as Staff
  participant A as API
  participant D as PostgreSQL
  S->>A: Upload the file
  A->>A: Check size, type and columns
  alt Wrong file
    A-->>S: Refused with the reason
  else File is fine
    A->>D: Save the upload as processing
    A-->>S: Upload ID
    A->>A: Check every row
    A->>D: Save customers, tags, consent and bad rows together
    S->>A: Ask for the result
    A-->>S: Total, added, merged, rejected
  end
```

## The file

The first row holds the column names. Their order does not matter, and other columns are ignored.

| Column | Needed | What to write |
| --- | --- | --- |
| `name` | Column yes, value no | Up to 100 characters |
| `phone` | Yes | An Indian mobile number, in any usual way of writing |
| `consent` | Column yes, value no | yes or no. Blank means no |
| `consent source` | When consent is yes | billing form, signed form, website, shop visit or phone call |
| `consent date` | When consent is yes | DD/MM/YYYY, such as 31/01/2026 |
| `tags` | No | Up to 20 tags, with ; or , between them |

An example:

```csv
name,phone,consent,consent source,consent date,tags
Test Asha,98765 43210,yes,billing form,31/01/2026,VIP; Pune
Test Bala,98765 43211,,,,
```

| Limit | Value |
| --- | --- |
| File type | .xlsx or .csv. In Excel, only the first sheet is read |
| File size | 10 MB |
| Rows | 50,000 |
| Different tags in one file | 100 |
| Uploads per user | 10 in 10 minutes |

## What happens to a row

```mermaid
flowchart TD
  A[Row] --> B{Correct number?}
  B -- No --> X[Rejected with a reason]
  B -- Yes --> C{Consent is yes?}
  C -- Yes --> D{Source and date are fine?}
  D -- No --> X
  D -- Yes --> E{Number already saved?}
  C -- No or blank --> E
  E -- No --> F[Added]
  E -- Yes --> G[Merged]
```

- **Merged rows:** the saved name stays, and a blank name is filled in. New tags are added, and old tags stay.
- **The same number twice in one file:** the first name wins, all tags are kept, and the newest consent counts.
- **STOP:** a file never undoes a STOP, even if it says yes.
- **Consent no or blank:** it does not end a consent that is already saved. Use the opt-out API for that.
- **The same file again:** nothing changes, because a consent is added only if it is newer.
- **New tags** are created. `VIP` and `vip` are the same tag.

The system checks how a row is written, not whether it is true. It cannot know if a number is in use, or if the customer really agreed.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 401 | `not_logged_in` | No login |
| 403 | `csrf_failed` | The CSRF token is missing or wrong |
| 404 | `not_found` | The upload does not exist, or belongs to someone else |
| 413 | `file_too_large` | The file has more than 10 MB |
| 422 | `wrong_input` | No file was sent |
| 422 | `wrong_file` | Wrong type, missing columns, a password, or a damaged file |
| 429 | `too_many_requests` | More than 10 uploads in 10 minutes |

A problem that is found later, such as too many rows, sets the upload to `failed` and is explained in `error`.

## Stored data

| Table | What it stores |
| --- | --- |
| `imports` | File name, who uploaded it, status and totals |
| `import_rejections` | Bad rows with name, number and reason |
| `consent_events` | Each consent, with the upload and the row number as proof |

- The file itself is not kept.
- Bad rows hold names and numbers. Rows older than 30 days are deleted at the next upload, and erasing a customer also clears their bad rows.
- The audit log saves `contact.imported` with the totals, but no names or numbers.

## Safety rules

- **All or nothing:** if anything fails halfway, no customer from the file is saved.
- **Server stops:** the upload shows as failed the next time someone opens it, from 2 minutes after the start. Then upload the file again.
- **Two uploads at once:** they are saved one after the other.
- **Dangerous files:** the login and the size are checked before the file is read. Excel files that unpack to a huge size, or try to open files of the server, are refused.

## Tests

94 backend tests were added with this module, and CI runs them on every pull request. Most are in the `modules/imports` folders of `apps/api/tests`.

On a test machine, 10,000 rows took 3.5 seconds and 50,000 rows 17 seconds. The target is 10,000 rows in 2 minutes.

## Code

| Path in `apps/api/src/modules/imports` | Contents |
| --- | --- |
| `validations/uploaded_file.py` | Takes the file from the request and checks its size |
| `utils/file_reader_util.py` | Reads .xlsx and .csv safely |
| `utils/row_check_util.py` | Checks each row and joins rows with one number |
| `services/process_import_service.py` | The work in the background |
| `constants/import_constants.py` | All limits |
