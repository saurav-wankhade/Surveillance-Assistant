
-- ==========================================
-- Surveillance Intelligence
-- Migration 0002: Authentication
-- ==========================================

-- Administrator account
CREATE TABLE admin_users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Server-managed administrator sessions
CREATE TABLE admin_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_user_id UUID NOT NULL
        REFERENCES admin_users(id) ON DELETE CASCADE,

    token_hash CHAR(64) NOT NULL UNIQUE,
    csrf_token_hash CHAR(64) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at TIMESTAMPTZ,

    CHECK (expires_at > created_at)
);

CREATE INDEX idx_admin_sessions_user
    ON admin_sessions(admin_user_id);

CREATE INDEX idx_admin_sessions_expiry
    ON admin_sessions(expires_at);

CREATE INDEX idx_admin_sessions_active
    ON admin_sessions(token_hash)
    WHERE revoked_at IS NULL;
