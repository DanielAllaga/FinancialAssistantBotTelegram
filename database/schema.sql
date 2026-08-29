
-- ============================================================
-- EXPENSES
-- ============================================================

CREATE TABLE IF NOT EXISTS expenses (

    id BIGSERIAL PRIMARY KEY,

    user_id BIGINT NOT NULL,

    amount NUMERIC(12, 2) NOT NULL CHECK (amount > 0),

    currency VARCHAR(3) NOT NULL DEFAULT 'PHP',

    category VARCHAR(50) NOT NULL,

    description TEXT,

    expense_date TIMESTAMPTZ NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_expenses_user_date
ON expenses (user_id, expense_date);

CREATE INDEX IF NOT EXISTS idx_expenses_user_category
ON expenses (user_id, category);

-- ============================================================
-- CONVERSATION SESSIONS
-- ============================================================

CREATE TABLE IF NOT EXISTS conversation_sessions (
    id BIGSERIAL PRIMARY KEY,

    user_id BIGINT NOT NULL,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    memory_context JSONB NOT NULL DEFAULT '{}'::jsonb,

    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    ended_at TIMESTAMPTZ,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_conversation_sessions_user_active
ON conversation_sessions (user_id, is_active);


-- ============================================================
-- CONVERSATION MESSAGES
-- ============================================================

CREATE TABLE IF NOT EXISTS conversation_messages (
    id BIGSERIAL PRIMARY KEY,

    session_id BIGINT NOT NULL
        REFERENCES conversation_sessions(id)
        ON DELETE CASCADE,

    role VARCHAR(20) NOT NULL
        CHECK (role IN ('user', 'assistant')),

    content TEXT NOT NULL,

    agent VARCHAR(50),

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_conversation_messages_session
ON conversation_messages (session_id, created_at);

CREATE UNIQUE INDEX IF NOT EXISTS uq_conversation_sessions_one_active
ON conversation_sessions (user_id)
WHERE is_active = TRUE;