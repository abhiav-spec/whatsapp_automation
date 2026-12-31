-- WhatsApp marketing automation: database schema (PostgreSQL 14 or newer)
--
-- Load into an empty database:
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f schema.sql
--
-- Notes
--   * All times are stored with time zone. Show them in Asia/Kolkata in the portals.
--   * No secrets belong in this database. Tokens stay in environment variables.
--   * Consent changes only by adding a row to consent_events. Triggers do the rest.

BEGIN;

-- ---------------------------------------------------------------------------
-- 1. Types
-- ---------------------------------------------------------------------------

CREATE TYPE user_role       AS ENUM ('admin', 'staff');
CREATE TYPE consent_status  AS ENUM ('none', 'granted', 'opted_out');
CREATE TYPE consent_action  AS ENUM ('granted', 'opted_out', 'restored');
CREATE TYPE import_status   AS ENUM ('processing', 'completed', 'failed');
CREATE TYPE campaign_status AS ENUM ('draft', 'pending_approval', 'scheduled', 'sending',
                                     'paused', 'completed', 'cancelled');
CREATE TYPE message_status  AS ENUM ('queued', 'sending', 'accepted', 'sent', 'delivered',
                                     'read', 'failed', 'skipped', 'unknown');
CREATE TYPE reply_status    AS ENUM ('none', 'sending', 'accepted', 'failed', 'unknown');
CREATE TYPE rule_action     AS ENUM ('opt_out', 'reply', 'reply_interested', 'handover', 'menu');
CREATE TYPE follow_up_status AS ENUM ('open', 'closed');

-- ---------------------------------------------------------------------------
-- 2. Staff and login
-- ---------------------------------------------------------------------------

CREATE TABLE users (
    id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name                 text NOT NULL CHECK (btrim(name) <> ''),
    email                text NOT NULL CHECK (email = lower(btrim(email)) AND email LIKE '%_@_%'),
    password_hash        text NOT NULL,                       -- Argon2id, never the password
    role                 user_role NOT NULL DEFAULT 'staff',
    is_active            boolean NOT NULL DEFAULT true,
    must_change_password boolean NOT NULL DEFAULT true,
    failed_login_count   integer NOT NULL DEFAULT 0 CHECK (failed_login_count >= 0),
    locked_until         timestamptz,
    last_login_at        timestamptz,
    created_by           uuid REFERENCES users (id),          -- empty for the first admin
    created_at           timestamptz NOT NULL DEFAULT now(),
    updated_at           timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT users_email_unique UNIQUE (email)
);

CREATE TABLE user_sessions (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),   -- the login token carries this ID
    user_id     uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    portal      user_role NOT NULL,                           -- which portal the login works for
    ip_address  inet,
    user_agent  text,
    created_at  timestamptz NOT NULL DEFAULT now(),
    expires_at  timestamptz NOT NULL,
    revoked_at  timestamptz,
    CHECK (expires_at > created_at)
);
CREATE INDEX user_sessions_user_idx ON user_sessions (user_id) WHERE revoked_at IS NULL;

-- One row per refresh token. Each works once; using it again ends the whole login.
CREATE TABLE refresh_tokens (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id uuid NOT NULL REFERENCES user_sessions (id) ON DELETE CASCADE,
    token_hash bytea NOT NULL UNIQUE,                         -- SHA-256, never the token itself
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    used_at    timestamptz,
    CHECK (expires_at > created_at)
);
CREATE INDEX refresh_tokens_session_idx ON refresh_tokens (session_id);

-- A login that passed the password check and is waiting for an OTP code.
CREATE TABLE login_challenges (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    portal     user_role NOT NULL,
    token_hash bytea NOT NULL UNIQUE,                         -- SHA-256, never the token itself
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    used_at    timestamptz,
    CHECK (expires_at > created_at)
);
CREATE INDEX login_challenges_user_idx ON login_challenges (user_id);

CREATE TABLE user_otp (
    user_id          uuid PRIMARY KEY REFERENCES users (id) ON DELETE CASCADE,
    secret_encrypted bytea NOT NULL,                          -- encrypted with OTP_ENCRYPTION_KEY
    confirmed_at     timestamptz,                             -- empty until the first correct code
    last_used_step   bigint,                                  -- stops a code being used twice
    created_at       timestamptz NOT NULL DEFAULT now(),
    updated_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE recovery_codes (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    code_hash  bytea NOT NULL,                                -- SHA-256 of an 80-bit random code
    created_at timestamptz NOT NULL DEFAULT now(),
    used_at    timestamptz,
    UNIQUE (user_id, code_hash)
);

-- ---------------------------------------------------------------------------
-- 3. Contacts, imports and consent
-- ---------------------------------------------------------------------------

CREATE TABLE contacts (
    id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name               text,
    phone              text CHECK (phone ~ '^[1-9][0-9]{7,14}$'),  -- 919876543210, digits only
    phone_hash         bytea,                                 -- HMAC-SHA256 made by the backend
    whatsapp_user_id   text,                                  -- Meta business-scoped user ID
    consent_status     consent_status NOT NULL DEFAULT 'none',
    consented_at       timestamptz,
    opted_out_at       timestamptz,
    last_interested_at timestamptz,
    created_by         uuid REFERENCES users (id),
    erased_at          timestamptz,
    created_at         timestamptz NOT NULL DEFAULT now(),
    updated_at         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT contacts_phone_unique            UNIQUE (phone),
    CONSTRAINT contacts_whatsapp_user_id_unique UNIQUE (whatsapp_user_id),
    CONSTRAINT contacts_phone_or_erased CHECK (
        (erased_at IS NULL AND phone IS NOT NULL AND phone_hash IS NOT NULL)
        OR (erased_at IS NOT NULL AND phone IS NULL AND phone_hash IS NULL)
    )
);
CREATE INDEX contacts_name_idx    ON contacts (lower(name));
CREATE INDEX contacts_consent_idx ON contacts (consent_status) WHERE erased_at IS NULL;

-- Opted-out people whose data was erased. Only a one-way hash is kept.
CREATE TABLE suppressed_phones (
    phone_hash bytea PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE imports (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       uuid NOT NULL REFERENCES users (id),
    file_name     text NOT NULL,
    status        import_status NOT NULL DEFAULT 'processing',
    total_rows    integer NOT NULL DEFAULT 0 CHECK (total_rows >= 0),
    added_rows    integer NOT NULL DEFAULT 0 CHECK (added_rows >= 0),
    merged_rows   integer NOT NULL DEFAULT 0 CHECK (merged_rows >= 0),
    rejected_rows integer NOT NULL DEFAULT 0 CHECK (rejected_rows >= 0),
    error         text,
    created_at    timestamptz NOT NULL DEFAULT now(),
    completed_at  timestamptz
);
CREATE INDEX imports_user_idx ON imports (user_id, created_at DESC);

-- Holds raw customer input, so delete these rows after 30 days.
CREATE TABLE import_rejections (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    import_id  uuid NOT NULL REFERENCES imports (id) ON DELETE CASCADE,
    row_number integer NOT NULL CHECK (row_number > 0),
    raw_name   text,
    raw_phone  text,
    reason     text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (import_id, row_number)
);

-- The history of every consent change. Rows are added, never edited.
CREATE TABLE consent_events (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    contact_id  uuid NOT NULL REFERENCES contacts (id),
    action      consent_action NOT NULL,
    source      text NOT NULL CHECK (btrim(source) <> ''),    -- billing_form, website, whatsapp_reply...
    proof_note  text,
    user_id     uuid REFERENCES users (id),                   -- empty when the system did it
    import_id   uuid REFERENCES imports (id),
    occurred_at timestamptz NOT NULL DEFAULT now(),           -- when the customer agreed or stopped
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX consent_events_contact_idx ON consent_events (contact_id, id DESC);

CREATE TABLE tags (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name       text NOT NULL CHECK (btrim(name) <> ''),
    created_by uuid REFERENCES users (id),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX tags_name_unique ON tags (lower(name));

CREATE TABLE contact_tags (
    contact_id uuid NOT NULL REFERENCES contacts (id) ON DELETE CASCADE,
    tag_id     uuid NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
    PRIMARY KEY (contact_id, tag_id)
);
CREATE INDEX contact_tags_tag_idx ON contact_tags (tag_id);

-- ---------------------------------------------------------------------------
-- 4. WhatsApp account, templates and campaigns
-- ---------------------------------------------------------------------------

-- Latest facts read from Meta, plus the emergency stop used after serious errors.
CREATE TABLE whatsapp_account (
    phone_number_id text PRIMARY KEY,
    display_phone   text,
    daily_limit     integer NOT NULL DEFAULT 250 CHECK (daily_limit > 0),
    is_unlimited    boolean NOT NULL DEFAULT false,
    quality_rating  text,
    sending_paused  boolean NOT NULL DEFAULT false,
    pause_reason    text,
    checked_at      timestamptz,
    updated_at      timestamptz NOT NULL DEFAULT now(),
    CHECK (NOT sending_paused OR pause_reason IS NOT NULL)
);

CREATE TABLE templates (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    meta_template_id text NOT NULL UNIQUE,
    name             text NOT NULL,
    language         text NOT NULL,                           -- en, hi, en_US...
    category         text NOT NULL,                           -- MARKETING, UTILITY...
    status           text NOT NULL,                           -- text, because Meta adds new values
    body             text NOT NULL,
    components       jsonb NOT NULL DEFAULT '[]',
    synced_at        timestamptz NOT NULL DEFAULT now(),
    created_at       timestamptz NOT NULL DEFAULT now(),
    updated_at       timestamptz NOT NULL DEFAULT now(),
    UNIQUE (name, language)
);

CREATE TABLE campaigns (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name              text NOT NULL CHECK (btrim(name) <> ''),
    template_id       uuid NOT NULL REFERENCES templates (id),
    body_snapshot     text,                                   -- message text as confirmed
    variable_map      jsonb NOT NULL DEFAULT '{}',            -- {"1": "contact.name", "2": "20%"}
    audience          jsonb NOT NULL DEFAULT '{}',            -- {"tag_ids": [...], "match": "any"}
    status            campaign_status NOT NULL DEFAULT 'draft',
    requires_approval boolean NOT NULL DEFAULT false,         -- copied from REQUIRE_ADMIN_APPROVAL
    scheduled_at      timestamptz,
    estimated_cost    numeric(12, 2) CHECK (estimated_cost >= 0),  -- rupees, with GST
    pause_reason      text,
    created_by        uuid NOT NULL REFERENCES users (id),
    confirmed_at      timestamptz,
    approved_by       uuid REFERENCES users (id),
    approved_at       timestamptz,
    started_at        timestamptz,
    completed_at      timestamptz,
    created_at        timestamptz NOT NULL DEFAULT now(),
    updated_at        timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT campaigns_approval_pair CHECK ((approved_by IS NULL) = (approved_at IS NULL)),
    CONSTRAINT campaigns_need_approval CHECK (
        status IN ('draft', 'pending_approval', 'cancelled')
        OR NOT requires_approval
        OR approved_at IS NOT NULL
    ),
    CONSTRAINT campaigns_need_confirmation CHECK (
        status IN ('draft', 'cancelled')
        OR (confirmed_at IS NOT NULL AND body_snapshot IS NOT NULL)
    ),
    CONSTRAINT campaigns_need_schedule CHECK (status <> 'scheduled' OR scheduled_at IS NOT NULL)
);
CREATE INDEX campaigns_owner_idx ON campaigns (created_by, created_at DESC);
CREATE INDEX campaigns_due_idx   ON campaigns (scheduled_at) WHERE status = 'scheduled';

-- ---------------------------------------------------------------------------
-- 5. Outgoing messages (this table is also the sending queue)
-- ---------------------------------------------------------------------------

CREATE TABLE messages (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),  -- sent as biz_opaque_callback_data
    campaign_id     uuid NOT NULL REFERENCES campaigns (id),
    contact_id      uuid NOT NULL REFERENCES contacts (id),
    is_test         boolean NOT NULL DEFAULT false,
    variables       jsonb NOT NULL DEFAULT '{}',
    status          message_status NOT NULL DEFAULT 'queued',
    wamid           text UNIQUE,                              -- Meta's message ID
    attempts        integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    next_attempt_at timestamptz NOT NULL DEFAULT now(),
    published_at    timestamptz,                              -- when the dispatcher queued it
    skip_reason     text,
    error_code      integer,
    error_detail    text,
    send_started_at timestamptz,
    accepted_at     timestamptz,
    sent_at         timestamptz,
    delivered_at    timestamptz,
    read_at         timestamptz,
    failed_at       timestamptz,
    created_at      timestamptz NOT NULL DEFAULT now(),
    updated_at      timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT messages_skip_reason CHECK (status <> 'skipped' OR skip_reason IS NOT NULL)
);
-- One real message per customer per campaign. Test messages do not count.
CREATE UNIQUE INDEX messages_once_per_campaign ON messages (campaign_id, contact_id) WHERE NOT is_test;
CREATE INDEX messages_queue_idx   ON messages (next_attempt_at, created_at) WHERE status = 'queued';
CREATE INDEX messages_stuck_idx   ON messages (send_started_at) WHERE status IN ('sending', 'unknown');
CREATE INDEX messages_report_idx  ON messages (campaign_id, status);
CREATE INDEX messages_contact_idx ON messages (contact_id, send_started_at DESC);
CREATE INDEX messages_daily_idx   ON messages (send_started_at, contact_id) WHERE send_started_at IS NOT NULL;

-- ---------------------------------------------------------------------------
-- 6. Webhook events, customer replies and follow-ups
-- ---------------------------------------------------------------------------

-- One row per message or status inside a webhook. Delete rows after 30 days.
CREATE TABLE webhook_events (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_key    text NOT NULL UNIQUE,                        -- message ID, or message ID + status
    field        text NOT NULL,                               -- messages, user_preferences...
    payload      jsonb NOT NULL,
    contact_id   uuid REFERENCES contacts (id),
    attempts     integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    last_error   text,
    received_at  timestamptz NOT NULL DEFAULT now(),
    published_at timestamptz,                                 -- when the dispatcher queued it
    processed_at timestamptz
);
CREATE INDEX webhook_events_todo_idx     ON webhook_events (id) WHERE processed_at IS NULL;
CREATE INDEX webhook_events_received_idx ON webhook_events (received_at);
CREATE INDEX webhook_events_contact_idx  ON webhook_events (contact_id);

CREATE TABLE auto_reply_rules (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name       text NOT NULL CHECK (btrim(name) <> ''),
    language   text NOT NULL DEFAULT 'en',
    action     rule_action NOT NULL,
    reply_text text NOT NULL CHECK (btrim(reply_text) <> '' AND length(reply_text) <= 4096),
    is_active  boolean NOT NULL DEFAULT true,
    updated_by uuid REFERENCES users (id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT auto_reply_stop_always_on CHECK (action <> 'opt_out' OR is_active)
);
CREATE UNIQUE INDEX auto_reply_one_menu ON auto_reply_rules (language) WHERE action = 'menu' AND is_active;

-- A keyword belongs to one rule only, so a reply can never match two rules.
CREATE TABLE auto_reply_keywords (
    keyword text PRIMARY KEY CHECK (keyword = lower(btrim(keyword)) AND keyword <> ''),
    rule_id uuid NOT NULL REFERENCES auto_reply_rules (id) ON DELETE CASCADE
);
CREATE INDEX auto_reply_keywords_rule_idx ON auto_reply_keywords (rule_id);

CREATE TABLE inbound_messages (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    wamid            text NOT NULL UNIQUE,                    -- stops a repeated webhook replying twice
    contact_id       uuid REFERENCES contacts (id),           -- empty when nobody matches
    from_phone       text,
    from_user_id     text,
    reply_to_message uuid REFERENCES messages (id),           -- campaign message they answered
    message_type     text NOT NULL,                           -- text, button, image, audio...
    body             text,
    button_payload   text,
    received_at      timestamptz NOT NULL,
    rule_id          uuid REFERENCES auto_reply_rules (id) ON DELETE SET NULL,
    reply_status     reply_status NOT NULL DEFAULT 'none',
    reply_text       text,
    reply_wamid      text UNIQUE,
    reply_error_code integer,
    replied_at       timestamptz,
    created_at       timestamptz NOT NULL DEFAULT now(),
    CHECK (reply_status = 'none' OR reply_text IS NOT NULL)
);
CREATE INDEX inbound_messages_contact_idx ON inbound_messages (contact_id, received_at DESC);
CREATE INDEX inbound_messages_unmatched_idx ON inbound_messages (received_at DESC) WHERE contact_id IS NULL;

CREATE TABLE follow_ups (
    id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    contact_id         uuid NOT NULL REFERENCES contacts (id),
    inbound_message_id uuid REFERENCES inbound_messages (id),
    assigned_to        uuid REFERENCES users (id),            -- empty: admins pick it up
    reason             text NOT NULL,
    status             follow_up_status NOT NULL DEFAULT 'open',
    note               text,
    closed_by          uuid REFERENCES users (id),
    closed_at          timestamptz,
    created_at         timestamptz NOT NULL DEFAULT now(),
    updated_at         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT follow_ups_close_needs_note CHECK (
        (status = 'open' AND closed_at IS NULL)
        OR (status = 'closed' AND closed_at IS NOT NULL AND btrim(coalesce(note, '')) <> '')
    )
);
CREATE UNIQUE INDEX follow_ups_one_open ON follow_ups (contact_id) WHERE status = 'open';
CREATE INDEX follow_ups_assigned_idx ON follow_ups (assigned_to, created_at DESC) WHERE status = 'open';

-- ---------------------------------------------------------------------------
-- 7. Alerts and activity log
-- ---------------------------------------------------------------------------

CREATE TABLE alerts (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_key   text NOT NULL,                                -- token_expired, campaign:<id>...
    message     text NOT NULL,
    details     jsonb NOT NULL DEFAULT '{}',
    resolved_by uuid REFERENCES users (id),
    resolved_at timestamptz,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX alerts_one_open ON alerts (alert_key) WHERE resolved_at IS NULL;

-- Who did what. Never put phone numbers, passwords or tokens in details.
CREATE TABLE audit_logs (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id     uuid REFERENCES users (id),                   -- empty when the system did it
    action      text NOT NULL,                                -- user.login, campaign.confirm...
    record_type text,
    record_id   text,
    details     jsonb NOT NULL DEFAULT '{}',
    ip_address  inet,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_logs_user_idx   ON audit_logs (user_id, id DESC);
CREATE INDEX audit_logs_record_idx ON audit_logs (record_type, record_id);

-- ---------------------------------------------------------------------------
-- 8. Rules the database enforces
-- ---------------------------------------------------------------------------

CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END $$;

DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['users', 'user_otp', 'contacts', 'whatsapp_account', 'templates', 'campaigns',
                             'messages', 'auto_reply_rules', 'follow_ups'] LOOP
        EXECUTE format('CREATE TRIGGER %I BEFORE UPDATE ON %I
                        FOR EACH ROW EXECUTE FUNCTION set_updated_at()', t || '_updated_at', t);
    END LOOP;
END $$;

-- History tables: no edits and no deletes. erase_contact() is the only exception.
CREATE FUNCTION block_history_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'UPDATE' AND TG_TABLE_NAME = 'consent_events'
       AND current_setting('app.erasing', true) = 'on' THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION '% rows cannot be changed or deleted', TG_TABLE_NAME
        USING ERRCODE = 'restrict_violation';
END $$;

CREATE TRIGGER consent_events_locked BEFORE UPDATE OR DELETE ON consent_events
    FOR EACH ROW EXECUTE FUNCTION block_history_change();
CREATE TRIGGER audit_logs_locked BEFORE UPDATE OR DELETE ON audit_logs
    FOR EACH ROW EXECUTE FUNCTION block_history_change();

-- New contacts start without consent, or opted out if their number is suppressed.
CREATE FUNCTION contact_before_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.consent_status := 'none';
    NEW.consented_at := NULL;
    NEW.opted_out_at := NULL;
    IF EXISTS (SELECT 1 FROM suppressed_phones s WHERE s.phone_hash = NEW.phone_hash) THEN
        NEW.consent_status := 'opted_out';
        NEW.opted_out_at := now();
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER contacts_start_state BEFORE INSERT ON contacts
    FOR EACH ROW EXECUTE FUNCTION contact_before_insert();

CREATE FUNCTION contact_consent_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.consent_status IS DISTINCT FROM OLD.consent_status AND pg_trigger_depth() < 2 THEN
        RAISE EXCEPTION 'Change consent by adding a consent_events row'
            USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER contacts_consent_guard BEFORE UPDATE ON contacts
    FOR EACH ROW EXECUTE FUNCTION contact_consent_guard();

-- A consent event updates the contact. An opt-out also skips queued messages.
CREATE FUNCTION apply_consent_event() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE c contacts%ROWTYPE;
BEGIN
    SELECT * INTO c FROM contacts WHERE id = NEW.contact_id FOR UPDATE;

    IF c.erased_at IS NOT NULL THEN
        RAISE EXCEPTION 'This contact was erased' USING ERRCODE = 'check_violation';
    END IF;

    IF NEW.action = 'granted' THEN
        IF c.consent_status = 'opted_out' THEN
            RAISE EXCEPTION 'This contact opted out. Only an admin can restore consent'
                USING ERRCODE = 'check_violation';
        END IF;
        UPDATE contacts SET consent_status = 'granted', consented_at = NEW.occurred_at
        WHERE id = c.id;

    ELSIF NEW.action = 'restored' THEN
        IF c.consent_status <> 'opted_out' THEN
            RAISE EXCEPTION 'Only an opted-out contact can be restored' USING ERRCODE = 'check_violation';
        END IF;
        IF btrim(coalesce(NEW.proof_note, '')) = '' THEN
            RAISE EXCEPTION 'Restoring consent needs a reason' USING ERRCODE = 'check_violation';
        END IF;
        IF NOT EXISTS (SELECT 1 FROM users u
                       WHERE u.id = NEW.user_id AND u.role = 'admin' AND u.is_active) THEN
            RAISE EXCEPTION 'Only an admin can restore consent' USING ERRCODE = 'check_violation';
        END IF;
        DELETE FROM suppressed_phones WHERE phone_hash = c.phone_hash;
        UPDATE contacts SET consent_status = 'granted', consented_at = NEW.occurred_at, opted_out_at = NULL
        WHERE id = c.id;

    ELSE  -- opted_out
        UPDATE contacts SET consent_status = 'opted_out',
                            opted_out_at = coalesce(c.opted_out_at, NEW.occurred_at)
        WHERE id = c.id;
        -- Rows a worker has locked are left alone: message_guard stops those.
        UPDATE messages SET status = 'skipped', skip_reason = 'opted_out'
        WHERE id IN (SELECT m.id FROM messages m
                     WHERE m.contact_id = c.id AND m.status = 'queued'
                     FOR UPDATE SKIP LOCKED);
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER consent_events_apply AFTER INSERT ON consent_events
    FOR EACH ROW EXECUTE FUNCTION apply_consent_event();

-- Messages: consent is checked when queued and again when sending starts.
-- Statuses only move forward, and an unknown message can never be queued again.
CREATE FUNCTION message_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    contact_state  consent_status;
    campaign_state campaign_status;
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.status NOT IN ('queued', 'skipped') THEN
            RAISE EXCEPTION 'A new message must be queued or skipped' USING ERRCODE = 'check_violation';
        END IF;
    ELSIF NEW.status IS DISTINCT FROM OLD.status THEN
        IF NOT (CASE OLD.status
            WHEN 'queued'    THEN NEW.status IN ('sending', 'skipped')
            WHEN 'sending'   THEN NEW.status IN ('queued', 'accepted', 'sent', 'delivered', 'read', 'failed', 'unknown')
            WHEN 'unknown'   THEN NEW.status IN ('accepted', 'sent', 'delivered', 'read', 'failed')
            WHEN 'accepted'  THEN NEW.status IN ('sent', 'delivered', 'read', 'failed')
            WHEN 'sent'      THEN NEW.status IN ('delivered', 'read', 'failed')
            WHEN 'delivered' THEN NEW.status = 'read'
            ELSE false
        END) THEN
            RAISE EXCEPTION 'Message status cannot go from % to %', OLD.status, NEW.status
                USING ERRCODE = 'check_violation';
        END IF;
    ELSE
        RETURN NEW;
    END IF;

    IF (TG_OP = 'INSERT' AND NEW.status = 'queued') OR (TG_OP = 'UPDATE' AND NEW.status = 'sending') THEN
        SELECT consent_status INTO contact_state FROM contacts
        WHERE id = NEW.contact_id AND erased_at IS NULL FOR SHARE;
        IF contact_state IS DISTINCT FROM 'granted' THEN
            RAISE EXCEPTION 'This contact has no active consent' USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    IF TG_OP = 'UPDATE' AND NEW.status = 'sending' THEN
        IF NOT NEW.is_test THEN
            SELECT status INTO campaign_state FROM campaigns WHERE id = NEW.campaign_id FOR SHARE;
            IF campaign_state IS DISTINCT FROM 'sending' THEN
                RAISE EXCEPTION 'The campaign is not sending' USING ERRCODE = 'check_violation';
            END IF;
        END IF;
        NEW.send_started_at := now();
        NEW.attempts := OLD.attempts + 1;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER messages_guard BEFORE INSERT OR UPDATE ON messages
    FOR EACH ROW EXECUTE FUNCTION message_guard();

-- ---------------------------------------------------------------------------
-- 9. Erasing a customer's personal data
-- ---------------------------------------------------------------------------

-- Keeps campaign totals, removes personal data, and remembers an opt-out as a hash.
CREATE FUNCTION erase_contact(p_contact_id uuid, p_user_id uuid) RETURNS void LANGUAGE plpgsql AS $$
DECLARE c contacts%ROWTYPE;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM users u
                   WHERE u.id = p_user_id AND u.role = 'admin' AND u.is_active) THEN
        RAISE EXCEPTION 'Only an admin can erase a contact' USING ERRCODE = 'insufficient_privilege';
    END IF;

    SELECT * INTO c FROM contacts WHERE id = p_contact_id FOR UPDATE;
    IF NOT FOUND OR c.erased_at IS NOT NULL THEN
        RAISE EXCEPTION 'Contact not found' USING ERRCODE = 'no_data_found';
    END IF;

    IF c.consent_status = 'opted_out' THEN
        INSERT INTO suppressed_phones (phone_hash) VALUES (c.phone_hash) ON CONFLICT DO NOTHING;
    END IF;

    UPDATE messages SET status = 'skipped', skip_reason = 'contact_erased'
    WHERE contact_id = c.id AND status = 'queued';
    -- Meta's message IDs can contain the phone number, so they go too.
    UPDATE messages SET variables = '{}', wamid = NULL, error_detail = NULL WHERE contact_id = c.id;

    UPDATE follow_ups SET status = 'closed', note = 'Contact erased',
                          closed_by = coalesce(closed_by, p_user_id), closed_at = coalesce(closed_at, now())
    WHERE contact_id = c.id;

    DELETE FROM webhook_events WHERE contact_id = c.id;
    UPDATE inbound_messages SET wamid = 'erased:' || id, reply_wamid = NULL, from_phone = NULL,
                                from_user_id = NULL, body = NULL, button_payload = NULL
    WHERE contact_id = c.id;
    DELETE FROM contact_tags WHERE contact_id = c.id;

    PERFORM set_config('app.erasing', 'on', true);
    UPDATE consent_events SET proof_note = NULL WHERE contact_id = c.id;
    PERFORM set_config('app.erasing', 'off', true);

    UPDATE contacts SET name = NULL, phone = NULL, phone_hash = NULL, whatsapp_user_id = NULL, erased_at = now()
    WHERE id = c.id;

    INSERT INTO audit_logs (user_id, action, record_type, record_id)
    VALUES (p_user_id, 'contact.erase', 'contact', c.id::text);
END $$;

-- ---------------------------------------------------------------------------
-- 10. Starting data
-- ---------------------------------------------------------------------------

-- STOP must work from day one. Admins add the other replies in the Admin portal.
WITH stop_rule AS (
    INSERT INTO auto_reply_rules (name, action, reply_text)
    VALUES ('Stop marketing', 'opt_out', 'You will not get any more offers from us.')
    RETURNING id
)
INSERT INTO auto_reply_keywords (keyword, rule_id)
SELECT k, id FROM stop_rule, unnest(ARRAY['stop', 'unsubscribe']) AS k;

-- Migration 0002
-- Shows the admin why the last check failed and since when sending is paused.
ALTER TABLE whatsapp_account
    ADD COLUMN number_status text,                            -- CONNECTED..., text because Meta adds new values
    ADD COLUMN check_error   text,                            -- empty when the last check worked
    ADD COLUMN paused_at     timestamptz,
    ADD CONSTRAINT whatsapp_account_paused_since CHECK (sending_paused = (paused_at IS NOT NULL));

COMMIT;
