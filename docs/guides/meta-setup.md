# Meta setup

How to connect the project to WhatsApp through Meta. Checked against Meta's pages on 31 December 2026.

## How Meta arranges things

```text
Facebook account
├── Meta app                  our software; webhooks are set here
└── Business portfolio        the company
    ├── WhatsApp account      one phone number and its profile
    └── Messaging account     templates, billing and payment method
```

In late 2026 Meta split the old "WhatsApp Business Account" (WABA) into the last two. See [Meta's explanation](https://developers.facebook.com/documentation/business-messaging/whatsapp/account-model-evolution).

| Setting in `apps/api/.env` | Name on Meta's pages | Secret |
| --- | --- | --- |
| `WHATSAPP_PHONE_NUMBER_ID` | Phone number ID | No |
| `WHATSAPP_MESSAGING_ACCOUNT_ID` | Messaging account ID, or WhatsApp Business Account ID | No |
| `WHATSAPP_ACCESS_TOKEN` | Access token | Yes |

The split does not change either ID, and we use one number with one Messaging account, so nothing else is needed today.

**Later:** Meta plans to replace the phone number ID in API addresses with a new WhatsApp account ID in the first half of 2028. Check this whenever `GRAPH_API_VERSION` is upgraded.

## Test setup

1. Create a business portfolio, then an app with the use case **Connect with customers through WhatsApp**.
2. Open the use case and press **Continue**. Meta gives a test number that can send to at most 5 phone numbers.
3. Open **Step 1. Try it out**. Put the two IDs, a temporary token and the API version (`GRAPH_API_VERSION=v25.0`) in `apps/api/.env`.
4. Run `python -m core.cli check-whatsapp` in `apps/api`. It must say "WhatsApp connected".

Use only your own team's phones as recipients. Never commit `.env` or show the token in a screenshot.

## Before real customers

1. **Step 2. Production setup:** company phone number, payment method, webhook, and a system user for the permanent token.
2. **Step 3. Business verification:** company documents for Meta to review.
