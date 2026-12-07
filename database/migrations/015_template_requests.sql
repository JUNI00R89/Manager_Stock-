CREATE TABLE template_requests (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL REFERENCES auth_users(id) ON DELETE CASCADE,
    business_id TEXT NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    request_key TEXT NOT NULL,
    body TEXT NOT NULL,
    total_min INTEGER NOT NULL,
    total_max INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    sent_at TEXT,
    attended_at TEXT,
    next_attempt TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(owner_id, request_key)
);
CREATE INDEX template_requests_pending ON template_requests(next_attempt) WHERE sent_at IS NULL;
-- Una sola solicitud por atender en cada negocio.
CREATE UNIQUE INDEX template_requests_open ON template_requests(business_id) WHERE attended_at IS NULL;
