# WhatsApp marketing automation flows

Dec 29, 2026 · Abhinav

A customer number moves through five flows: upload, campaign, sending, status and reply. The rules come from the [PRD](prd.md) and the [TRD](../architecture/trd.md).

## The full journey

1. **Setup:** an admin connects WhatsApp, creates staff accounts and loads the message templates Meta has approved.
2. **Upload:** staff upload a customer file, and the system cleans and checks every number.
3. **Campaign:** staff choose a template and an audience, check the preview and confirm.
4. **Sending:** RabbitMQ hands out the messages, and the sender sends one to each eligible customer.
5. **Status:** Meta reports whether each message was delivered, read or failed.
6. **Reply:** when a customer answers, the system replies automatically or alerts staff.
7. **Report:** staff see their own results, and admins see everyone’s.

## Where the message queue fits

RabbitMQ passes work between the parts of the system, so staff never wait for sending to finish.

| Part | Role | What it does |
| --- | --- | --- |
| Backend | Saves the work | Stores campaigns, messages and customer replies in PostgreSQL |
| Dispatcher | Producer | Finds saved work and puts tasks in RabbitMQ |
| RabbitMQ | Queue | Holds each task until a consumer finishes it |
| Sender | Consumer | Sends campaign messages to WhatsApp |
| Event processor | Consumer | Handles delivery statuses, STOP and automatic replies |

If RabbitMQ or a consumer stops, the work stays safe in PostgreSQL and continues after a restart. A task that fails 5 times moves to a separate queue, and the admin is alerted.

## Uploading customer numbers

Staff upload one file, and the system decides row by row who can be messaged.

![Contact upload flow: Only numbers with consent become ready for campaigns](../images/flow-upload.png)

Cleaning removes spaces, dashes, a leading 0 and the + sign. It then adds 91 to a 10-digit Indian number.

| Name | Number in file | Consent | Result |
| --- | --- | --- | --- |
| Customer A | 98765 43210 | Yes, billing form | Saved as 919876543210, ready |
| Customer B | +91-98765-43211 | Yes, website | Saved as 919876543211, ready |
| Customer C | 098765 43210 | Yes, billing form | Same number as Customer A, merged |
| Customer D | 98765 | Yes, billing form | Rejected, number too short |
| Customer E | 98765 43212 | Blank | Saved as 919876543212, messages blocked |

The file needs these columns: name, phone, consent, consent source and consent date. Tags are optional.

A new file never brings back a customer who opted out, even if it says consent is yes.

## Creating a campaign

1. Staff open the Staff portal, create a campaign and give it a name.
2. They choose a template that Meta has already approved, such as: “Hi {{1}}, get {{2}} off this week at our store. Reply STOP to opt out.”
3. They set what fills each blank, such as the customer’s name and the discount.
4. They choose the audience by tag, such as “Regular customers”.
5. The system shows how many customers are eligible, how many are blocked and why, a sample message and the estimated cost.
6. They send a test message to their own number.
7. They confirm: send now or schedule for later.
8. If admin approval is switched on, the campaign waits until an admin approves it in the Admin portal.
9. The system fixes the audience and creates one queued message per customer.

Staff can pause or cancel their own campaign. Messages already sent cannot be recalled.

## Sending messages

The dispatcher releases about 5 messages a second to RabbitMQ, and the sender sends them, even after staff close the browser.

![Message sending flow: Every message passes four checks before it is sent](../images/flow-sending.png)

A missing answer from Meta is never treated as a failure, because the message may already have been sent. This prevents duplicates.

With a new account’s limit of 250 people in 24 hours, a campaign for 1,000 customers continues automatically over 4 days.

## Delivery status and reports

Meta sends each status to the webhook, and the report updates while the campaign runs.

| Status | What it means |
| --- | --- |
| Queued | Saved and waiting to be sent |
| Accepted | Meta received the request |
| Sent | Sent from WhatsApp’s servers |
| Delivered | Reached the customer’s phone |
| Read | Opened, if the customer has read receipts on |
| Failed | Not delivered, with the reason shown |
| Skipped | Not sent, because of a consent, opt-out, limit or cancelled campaign rule |
| Unknown | No clear answer from Meta, needs an admin check |

Staff see reports for their own campaigns. Admins see all campaigns, plus which staff member sent each one.

## Automatic replies

Replies use fixed keywords and buttons, not AI. An admin writes and edits every reply in the Admin portal.

![Automatic reply flow: STOP is always checked before any automatic reply](../images/flow-auto-reply.png)

The replies below are examples for the company to rewrite:

| Customer sends | System replies | System also does |
| --- | --- | --- |
| STOP | You will not get any more offers from us. | Records the opt-out, skips queued messages |
| OFFER | This week’s offer is \[offer details\]. | Marks the customer as interested |
| PRICE | See our price list here: \[link\]. | Marks the customer as interested |
| LOCATION or TIME | We are at \[address\], open \[hours\]. | Nothing more |
| HELP or CALL ME | Our team will contact you. You can also call \[number\]. | Opens a follow-up and alerts staff |
| Anything else, a photo or a voice note | Please choose: OFFER, PRICE, LOCATION or HELP. | Opens a follow-up if the next reply also has no match |

### Rules

- **24 hours:** an automatic reply is sent only within 24 hours of the customer’s message, as [WhatsApp’s policy](https://whatsappbusiness.com/policy/) requires.
- **A person is always reachable:** the menu and HELP reply give a way to contact the team, which the same policy requires.
- **One reply per message:** a repeated webhook or a repeated RabbitMQ task never causes a second reply.
- **Loop protection:** at most 5 automatic replies to one customer in an hour. After that, staff are alerted.
- **Languages:** each reply can have English and Hindi keywords and text.

### Follow-ups

A follow-up shows the customer’s name, number and messages. It goes to the staff member who sent the campaign, and admins see all of them. Staff call the customer, write a note and close it. Automatic replies then start again.

Version 1 has no chat box, so staff cannot type WhatsApp replies in the portal.

### Cost

Receiving messages is free. Automatic replies are service messages: the first 1,000 a month per business number are free, then ₹0.115 each plus GST, as [reported for October 2026](https://www.freepressjournal.in/tech/how-much-does-india-have-to-pay-for-whatsapp-messages-from-october-1).

## One customer, start to finish

This example can be tested for free with one phone on Meta’s test number. The times are examples.

| Time | What happens | Record saved |
| --- | --- | --- |
| 10:00 | Staff upload a file with Customer A’s number and consent | Contact ready |
| 10:05 | Staff create “Weekend offer”, check the preview and confirm | Campaign confirmed, message queued |
| 10:06 | The dispatcher puts a task in RabbitMQ, and the sender checks the rules and sends the template | Accepted |
| 10:06 | The message reaches the phone | Delivered |
| 10:15 | Customer A opens it | Read |
| 10:16 | Customer A replies PRICE | Reply saved, marked interested |
| 10:16 | The event processor takes the reply from RabbitMQ and sends the price list link | Automatic reply sent |
| 10:20 | Customer A replies CALL ME | Follow-up opened, staff alerted |
| 11:00 | Staff call the customer and close the follow-up | Note saved |
| Next week | Customer A replies STOP to a new offer | Opted out, one confirmation sent |
| Later | Staff upload the same number again | Still opted out, no messages |
