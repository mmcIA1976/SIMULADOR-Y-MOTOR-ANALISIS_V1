-- Online bot laboratory (paper trading). Separate tables; contest and user tables are untouched.
CREATE TABLE IF NOT EXISTS botlab_bots (
    id text PRIMARY KEY,
    name text NOT NULL,
    description text,
    definition jsonb NOT NULL,
    start_at timestamptz NOT NULL,
    capital double precision NOT NULL,
    risk_label text,
    validation text,
    status text NOT NULL DEFAULT 'active',
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS botlab_state (
    bot_id text PRIMARY KEY REFERENCES botlab_bots(id),
    last_decision_at timestamptz NOT NULL,
    closed_net double precision NOT NULL DEFAULT 0,
    ruined boolean NOT NULL DEFAULT false,
    updated_at timestamptz
);

CREATE TABLE IF NOT EXISTS botlab_positions (
    id bigserial PRIMARY KEY,
    bot_id text NOT NULL REFERENCES botlab_bots(id),
    symbol text NOT NULL,
    side text NOT NULL CHECK (side IN ('long', 'short')),
    entry_at timestamptz NOT NULL,
    entry_price double precision NOT NULL,
    tp_price double precision NOT NULL,
    sl_price double precision NOT NULL,
    notional double precision NOT NULL,
    hold_candles integer,
    exit_policy jsonb,
    flip_days integer,
    risk double precision NOT NULL,
    tag text,
    sigma double precision,
    status text NOT NULL CHECK (status IN ('open', 'closed')),
    exit_at timestamptz,
    exit_price double precision,
    reason text,
    ambiguous boolean,
    gross_pnl double precision,
    fees double precision,
    funding double precision,
    net_pnl double precision,
    mark_price double precision,
    unrealised double precision,
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (bot_id, symbol, entry_at)
);
CREATE INDEX IF NOT EXISTS botlab_positions_bot_status ON botlab_positions (bot_id, status);

CREATE TABLE IF NOT EXISTS botlab_equity (
    bot_id text NOT NULL,
    day date NOT NULL,
    equity double precision NOT NULL,
    realised double precision,
    unrealised double precision,
    open_positions integer,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (bot_id, day)
);

CREATE TABLE IF NOT EXISTS botlab_runs (
    id bigserial PRIMARY KEY,
    started_at timestamptz NOT NULL,
    finished_at timestamptz,
    status text NOT NULL,
    last_candle_at timestamptz,
    details jsonb
);

-- Same convention as the other tables: only the app's direct database connection reads/writes them.
ALTER TABLE botlab_bots ENABLE ROW LEVEL SECURITY;
ALTER TABLE botlab_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE botlab_positions ENABLE ROW LEVEL SECURITY;
ALTER TABLE botlab_equity ENABLE ROW LEVEL SECURITY;
ALTER TABLE botlab_runs ENABLE ROW LEVEL SECURITY;
