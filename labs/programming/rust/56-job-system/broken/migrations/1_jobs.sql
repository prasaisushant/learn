CREATE TABLE jobs (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind        text        NOT NULL,
    payload     jsonb       NOT NULL,
    -- Whoever gives the same key twice gets only one job.
    key         text        UNIQUE,
    state       text        NOT NULL DEFAULT 'waiting' CHECK (state IN ('waiting', 'running', 'done', 'dead')),
    run_at      timestamptz NOT NULL DEFAULT now(),
    attempt     int         NOT NULL DEFAULT 0,
    lease_until timestamptz,
    error       text
);
-- Small and fast, however many finished jobs there are.
CREATE INDEX jobs_waiting ON jobs (run_at, id) WHERE state = 'waiting';
CREATE INDEX jobs_running ON jobs (lease_until) WHERE state = 'running';

CREATE TABLE schedules (
    name    text        PRIMARY KEY,
    kind    text        NOT NULL,
    payload jsonb       NOT NULL,
    every   interval    NOT NULL CHECK (every > '0'),
    next_at timestamptz NOT NULL
);

-- Wakes the workers as soon as the transaction with the new job is through.
CREATE FUNCTION jobs_wake() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_notify('jobs', '');
    RETURN NULL;
END $$;
CREATE TRIGGER jobs_wake AFTER INSERT ON jobs FOR EACH STATEMENT EXECUTE FUNCTION jobs_wake();
