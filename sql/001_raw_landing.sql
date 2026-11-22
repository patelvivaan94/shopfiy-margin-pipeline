CREATE TABLE raw_shopify_events (
    webhook_id    TEXT PRIMARY KEY, -- provisional; confirmed or replaced by the Phase 2 retry experiment
    event_id      TEXT NOT NULL,
    topic         TEXT NOT NULL,
    shop_domain   TEXT NOT NULL,
    api_version   TEXT NOT NULL,
    triggered_at  TIMESTAMPTZ NOT NULL,
    received_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    payload       JSONB NOT NULL
);

CREATE INDEX raw_shopify_events_event_id_idx ON raw_shopify_events (event_id);
CREATE INDEX raw_shopify_events_topic_triggered_idx ON raw_shopify_events (topic, triggered_at);

CREATE TABLE raw_webhook_dlq (
    id            BIGSERIAL PRIMARY KEY,
    received_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    webhook_id    TEXT,
    event_id      TEXT,
    topic         TEXT,
    shop_domain   TEXT,
    headers       JSONB NOT NULL,
    raw_body      BYTEA NOT NULL,
    error_type    TEXT NOT NULL CHECK (error_type IN ('malformed_json', 'missing_header', 'schema_violation')),
    error_detail  TEXT NOT NULL,
    resolved_at   TIMESTAMPTZ
);
