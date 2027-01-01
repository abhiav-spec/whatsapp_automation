# WhatsApp marketing automation auto_replies module

Jan 1, 2027 · Abhinav

When a customer writes to us, the software answers by itself. It uses fixed keywords, not AI. An admin writes every answer.

**Status:** the backend is written in `apps/api/src/modules/auto_replies`. Opening a follow-up works too. Listing and closing follow-ups comes with the follow_ups module, so until then an open follow-up keeps the automatic replies quiet for that customer.

## The three APIs

Only admins can use them.

| API | What it does |
| --- | --- |
| `GET /auto-replies` | Lists all replies with their keywords |
| `POST /auto-replies` | Adds a reply |
| `PATCH /auto-replies/{id}` | Changes the name, text, keywords or language, or switches the reply on or off |

Example:

```json
{
  "name": "Price list",
  "action": "reply_interested",
  "keywords": ["price", "rate"],
  "reply_text": "See our price list here: https://example.com/prices",
  "language": "en"
}
```

| Action | What happens |
| --- | --- |
| `reply` | The text is sent |
| `reply_interested` | The text is sent, and the customer is marked as interested |
| `handover` | The text is sent, and a follow-up is opened for staff |
| `menu` | The text is sent when nothing else matches. It has no keywords, and each language has one menu |
| `opt_out` | The customer gets no more offers, and the text confirms it. It is there from the start and cannot be switched off |

There is no delete. Switch a reply off, and remove its keywords if another reply needs them.

## How one message is answered

The first line that fits decides.

| Check | Result |
| --- | --- |
| 1. It is a STOP | Opted out. One confirmation is sent, only for the first STOP |
| 2. A follow-up is open | No answer, because a person takes care of this customer |
| 3. A STOP word is inside a longer message, such as “stop sending this” | No answer, and a person looks at it |
| 4. A keyword or button matches | Its reply is sent |
| 5. Only “thanks”, “ok” or emoji | No answer |
| 6. Nothing matches | The menu, once. If the next message does not match either, a person looks at it |

Several messages are handled side by side. If a customer sends “price” and “call me” in the same second, the follow-up can open first, and then a person answers both.

Reactions and stickers get no answer. A photo or voice note gets the menu.

### Keywords

- Capitals, punctuation and emoji do not matter.
- The whole message can be the keyword. In a message of up to 5 words, the keyword can also be inside: “Price please”.
- “No offer please” does not count as OFFER.
- If a short message holds keywords of two replies, we do not guess. A request for a person always wins.
- A keyword belongs to one reply only. A STOP word cannot be used for another reply.
- A message in Hindi letters gets the Hindi menu, if there is one.

## Limits

| Limit | Why |
| --- | --- |
| One answer for each message | Also when Meta or RabbitMQ delivers it twice |
| 5 answers to one customer in an hour, then a follow-up | So that two robots cannot write to each other for ever. A STOP is always confirmed |
| Only within 23 hours 50 minutes after the message | Meta allows 24 hours. Later, a follow-up is opened |
| None while sending is paused | A follow-up is opened instead |

## Follow-ups

A follow-up goes to the staff member whose campaign the customer answered. If the customer did not mark a message, it is the campaign that wrote to them last in 7 days. Without one, or if that account is disabled, `assigned_to` is empty and an admin picks it up. A customer has at most one open follow-up.

| Reason | Meaning |
| --- | --- |
| `asked_for_person` | A `handover` keyword |
| `may_be_stop` | STOP inside a longer message. Ask the customer, or opt them out |
| `no_match` | The menu did not help, or there is no menu |
| `too_many_messages` | More than 5 answers in an hour |
| `too_late` | We received the message after Meta’s time limit |
| `reply_failed` | Meta did not take our answer |

## People who are not in our list

They get keyword replies and the menu too. If they ask for a person, they are added as a customer **without consent**, so no campaign goes to them. After an earlier STOP, they start as opted out. If Meta does not tell us their number, the admin gets the alert `call_without_number`. Messages of people who stay unknown are deleted after 30 days.

## Customers who wrote STOP

They still get an answer to a keyword, because they asked. They never get the menu.

## Sending

The decision is saved first, and the answer is sent after that.

| What Meta says | `reply_status` |
| --- | --- |
| Accepted | `accepted` |
| Too fast or a fault at Meta, or there is no connection | Tried 3 times within a few seconds, then `failed` |
| Another error | `failed`. Errors about the token, payment or a blocked account also pause all sending |
| No clear answer, or our program stopped in the middle | `unknown`. It is **never sent again**, because the customer may have it already |

Later news from Meta corrects `unknown`, and turns `accepted` into `failed` if the answer did not arrive.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| 404 | `not_found` | This reply does not exist |
| 422 | `keyword_taken` | Another reply has this keyword, also if it is switched off |
| 422 | `keyword_needed` | An active reply needs a keyword |
| 422 | `keyword_means_stop` | This keyword is a STOP word |
| 422 | `no_keywords` | The menu cannot have keywords |
| 422 | `menu_exists` | This language has an active menu |
| 422 | `stop_always_on` | The reply to STOP cannot be switched off |
| 422 | `wrong_input` | Something else in the request is wrong |

## Private data

- Erasing a customer empties their messages and Meta’s ID of our reply.
- The activity log saves who changed a reply, not the text.
- Logs hold no text of customers and no phone number.

## How to try it

1. In `apps/api`, run `python -m core.cli add-example-replies`. It adds OFFER, PRICE, LOCATION, HELP and a menu with example texts. It refuses to run in production.
2. Connect the webhook as described in [meta-setup.md](../guides/meta-setup.md).
3. Write `PRICE` to the test number from your own phone.

Before real customers write, replace the example texts. The `handover` text should hold a phone number, because [WhatsApp’s policy](https://whatsappbusiness.com/policy/) asks for a way to reach a person.

## Tests

104 backend tests were added with this module, and CI runs them on every pull request. They play the part of Meta. One runs the whole way with a real RabbitMQ.

## Code

| Path in `apps/api/src` | Contents |
| --- | --- |
| `modules/auto_replies/services/match_keyword_service.py` | What does the customer want? |
| `modules/auto_replies/services/reply_to_customer_service.py` | Decides what happens |
| `modules/auto_replies/services/send_reply_service.py` | Sends, and tries again when that is safe |
| `modules/auto_replies/services/save_reply_result_service.py` | Saves the result and later news |
| `modules/auto_replies/constants/auto_reply_constants.py` | Limits and lists of words |
| `modules/follow_ups/services/open_follow_up_service.py` | Opens a follow-up |
| `shared/utils/stop_word_util.py` | The STOP words |
