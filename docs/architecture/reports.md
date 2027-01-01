# WhatsApp marketing automation reports module

Jan 1, 2027 · Abhinav

Shows what happened to the messages. It only reads, and it never changes a campaign.

**Status:** the backend is written in `apps/api/src/modules/reports`.

## The three APIs

Admins see everything. Staff see only their own campaigns; for them, another one answers 404.

| API | What it does |
| --- | --- |
| `GET /dashboard?days=30` | The first page: totals, the 5 newest campaigns, customers and open work |
| `GET /campaigns/{id}/report` | Results of one campaign |
| `GET /campaigns/{id}/report/export` | A CSV file for Excel with one row for each customer |

## How messages are counted

| Number | Meaning |
| --- | --- |
| `customers` | All customers of the campaign |
| `waiting` | Not sent yet |
| `sent` | Meta accepted it. This includes delivered and read |
| `delivered` | It reached the phone. This includes read |
| `read` | Opened. The real number is higher, because people can switch off read receipts |
| `failed` | Meta refused it, or could not deliver it |
| `skipped` | We did not send it, for example after a STOP |
| `unknown` | No clear answer from Meta. It is not sent again |

`waiting + sent + failed + skipped + unknown = customers`, always. Test messages never count.

## The campaign report

Besides the totals:

| Field | Meaning |
| --- | --- |
| `skipped_because` | How many for each reason |
| `failures` | How many for each of Meta’s errors, in simple words |
| `replied`, `opted_out` | Customers who wrote back or said STOP within 7 days |
| `estimated_cost` | The price shown before confirming |
| `cost_of_delivered` | The same calculation for the messages that arrived |

A reply or STOP counts for the last campaign that the customer received before it, so it never counts twice.

Both prices are estimates in rupees with GST. They use `MARKETING_RATE_INR`. Only the invoice from Meta is exact.

## The dashboard

- `days` is 1 to 90. One day means today, and a day begins at midnight in India.
- `messages` counts messages we began to send in this time. Messages that still wait or were skipped are not in it.
- `campaigns` counts all campaigns for each status, and `customers` all customers. These two do not depend on `days`.
- Staff see the same customer numbers as admins, because all staff share the customer list.
- `sending_paused` shows everybody that an emergency stop is on.
- `open_alerts` is only for admins. Staff get `null`.

## The CSV file

Columns: name, phone, status, reason, sent at, delivered at, read at. Times are Indian time. A cell that Excel would run as a formula is turned into plain text. Erased customers stay in the file without name and number. Every export is saved in the activity log.

## Speed

Measured with 3 campaigns of 50,000 customers each: report and dashboard under 0.1 seconds, CSV file 0.6 seconds.

## Tests

24 backend tests were added with this module. They check every number, the 7 days, the Indian day and who may see what.
