-- Shows the admin why the last check failed and since when sending is paused.
ALTER TABLE whatsapp_account
    ADD COLUMN number_status text,                            -- CONNECTED..., text because Meta adds new values
    ADD COLUMN check_error   text,                            -- empty when the last check worked
    ADD COLUMN paused_at     timestamptz,
    ADD CONSTRAINT whatsapp_account_paused_since CHECK (sending_paused = (paused_at IS NOT NULL));
