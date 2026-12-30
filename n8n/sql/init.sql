CREATE DATABASE intake;
\connect intake

CREATE TABLE documents (
    id              bigserial PRIMARY KEY,
    sha256          text NOT NULL,
    file_name       text NOT NULL,
    sender          text,
    status          text NOT NULL CHECK (status IN ('clean', 'review', 'approved', 'rejected', 'failed', 'duplicate')),
    reasons         jsonb NOT NULL DEFAULT '[]',
    data            jsonb,
    model           text,
    input_tokens    int,
    output_tokens   int,
    cost_usd        numeric(10, 5),
    seconds         numeric(6, 2),
    qbo_bill_id     text,
    file_path       text,
    created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON documents (sha256);

CREATE TABLE review_queue (
    id              bigserial PRIMARY KEY,
    document_id     bigint NOT NULL REFERENCES documents (id),
    data            jsonb NOT NULL,
    reasons         jsonb NOT NULL,
    state           text NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'approved', 'rejected')),
    note            text,
    created_at      timestamptz NOT NULL DEFAULT now(),
    resolved_at     timestamptz
);
