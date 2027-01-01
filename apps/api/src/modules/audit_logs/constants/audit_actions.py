"""Names of recorded actions."""

from enum import StrEnum


class AuditAction(StrEnum):
    LOGIN = "auth.login"
    LOGOUT = "auth.logout"
    ACCOUNT_LOCKED = "auth.account_locked"
    PASSWORD_CHANGED = "auth.password_changed"  # noqa: S105 - a name, not a password
    REFRESH_REUSED = "auth.refresh_token_reused"
    OTP_SET_UP = "auth.otp_set_up"
    RECOVERY_CODE_USED = "auth.recovery_code_used"
    USER_CREATED = "user.created"
    USER_RENAMED = "user.renamed"
    USER_DISABLED = "user.disabled"
    USER_ENABLED = "user.enabled"
    PASSWORD_RESET = "user.password_reset"  # noqa: S105 - a name, not a password
    OTP_RESET = "user.otp_reset"
    CONTACT_CREATED = "contact.created"
    CONTACT_UPDATED = "contact.updated"
    CONTACTS_EXPORTED = "contact.exported"  # contact.erase is written by the database itself
    CONTACTS_IMPORTED = "contact.imported"
    TAG_CREATED = "tag.created"
    CONSENT_GRANTED = "consent.granted"
    CONSENT_OPTED_OUT = "consent.opted_out"
    CONSENT_RESTORED = "consent.restored"
    SENDING_PAUSED = "whatsapp.sending_paused"
    SENDING_RESUMED = "whatsapp.sending_resumed"
    TEMPLATES_SYNCED = "template.synced"
    CAMPAIGN_CREATED = "campaign.created"
    CAMPAIGN_UPDATED = "campaign.updated"
    CAMPAIGN_TESTED = "campaign.tested"
    CAMPAIGN_CONFIRMED = "campaign.confirmed"
    CAMPAIGN_APPROVED = "campaign.approved"
    CAMPAIGN_PAUSED = "campaign.paused"
    CAMPAIGN_RESUMED = "campaign.resumed"
    CAMPAIGN_CANCELLED = "campaign.cancelled"
    AUTO_REPLY_CREATED = "auto_reply.created"
    AUTO_REPLY_UPDATED = "auto_reply.updated"
    FOLLOW_UP_CLOSED = "follow_up.closed"
    REPORT_EXPORTED = "campaign.report_exported"
    ALERT_RESOLVED = "alert.resolved"
