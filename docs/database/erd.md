# WhatsApp marketing automation ERD

Dec 29, 2026 · Abhinav

The product stores its data in 24 tables. Contacts, campaigns and messages are at the centre.

## Full diagram

Read each line from the bar to the fork. For example, one contact has many messages.

![Full ERD, 20 tables: Contacts connect to almost everything the product stores](../images/erd-full.png)

The users table also links to contacts, tags, consent events, follow-ups and alerts, to show which staff member acted. Those lines are left out here to keep the picture clear, and the list at the end covers them. The picture shows the first 20 tables. The four login tables added later are under Supporting tables.

## Contacts and consent

A contact’s consent changes only when a new consent event is added, so the company can always show when and how a customer agreed.

![ERD: contacts and consent: Every consent change is kept as its own record](../images/erd-contacts.png)

PK is the table’s own ID, FK is a link to another table, and UQ means no two rows can share the value. The contact\_tags table lets one contact have many tags and one tag cover many contacts.

## Campaigns and messages

The messages table connects a campaign to a contact, and it is also the sending queue.

![ERD: campaigns and messages: Each customer gets one message per campaign](../images/erd-campaigns.png)

The database refuses a second real message for the same campaign and contact. The contacts table is shortened here.

## Replies and follow-ups

A customer’s reply is saved once, matched to a keyword rule, and turned into a follow-up when a person is needed.

![ERD: replies and follow-ups: Each customer reply gets at most one automatic answer](../images/erd-replies.png)

A reply can have no contact when the sender is unknown, and no rule when nothing matched. Contacts, users and messages are shortened here.

## Supporting tables

| Table | What it stores | Links to |
| --- | --- | --- |
| user\_sessions | Each login, which portal it is for and when it ends | users |
| refresh\_tokens | Hash of each refresh token and when it was used | user\_sessions |
| login\_challenges | An admin login waiting for its OTP code, for 5 minutes | users |
| user\_otp | The encrypted OTP secret, one row per admin | users |
| recovery\_codes | Hashes of the one-time recovery codes | users |
| audit\_logs | Who did what and when; cannot be edited | users |
| alerts | Problems for an admin, such as an expired token | users, when resolved |
| whatsapp\_account | Daily limit, quality rating, last check and emergency pause | None |
| suppressed\_phones | Scrambled numbers of erased customers who had opted out | None; checked when a contact is added |

The WhatsApp access token and App Secret are never stored in the database.

## All relationships

Every row below is one to many. A user also has at most one user\_otp row.

| One | Has many | Through |
| --- | --- | --- |
| users | user\_sessions, login\_challenges, recovery\_codes, audit\_logs, imports, consent\_events | user\_id |
| user\_sessions | refresh\_tokens | session\_id |
| users | users, contacts, tags | created\_by |
| users | campaigns | created\_by, approved\_by |
| users | follow\_ups | assigned\_to, closed\_by |
| users | auto\_reply\_rules | updated\_by |
| users | alerts | resolved\_by |
| contacts | consent\_events, contact\_tags, messages, inbound\_messages, follow\_ups, webhook\_events | contact\_id |
| tags | contact\_tags | tag\_id |
| imports | import\_rejections, consent\_events | import\_id |
| templates | campaigns | template\_id |
| campaigns | messages | campaign\_id |
| messages | inbound\_messages | reply\_to\_message |
| auto\_reply\_rules | auto\_reply\_keywords, inbound\_messages | rule\_id |
| inbound\_messages | follow\_ups | inbound\_message\_id |

A contact can have many follow-ups over time, but only one open at once.
