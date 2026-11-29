-- Suscripciones con Mercado Pago: sin plan gratis, prueba de 1 mes y verificación automática.
-- El antiguo plan "free" pasa a "none" (Sin plan: solo lectura).
UPDATE business_subscriptions SET plan_id='none', expires_at=NULL WHERE plan_id='free';
UPDATE business_subscriptions SET pending_plan_id=NULL, status='active' WHERE pending_plan_id='free';
ALTER TABLE business_subscriptions ADD COLUMN trial_ends_at TEXT;
ALTER TABLE business_subscriptions ADD COLUMN mp_preapproval_id TEXT;

-- Intento de pago: se crea cuando el propietario pulsa "Pagar". Su id (aleatorio, no
-- adivinable) viaja como external_reference y sirve para asociar la suscripción de
-- Mercado Pago al negocio correcto. Caduca a las 48 horas.
CREATE TABLE IF NOT EXISTS subscription_checkout_intents (
    id TEXT PRIMARY KEY,
    business_id TEXT NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    plan_id TEXT NOT NULL,
    with_trial INTEGER NOT NULL DEFAULT 0,
    created_by TEXT,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_checkout_intents_business ON subscription_checkout_intents(business_id, created_at DESC);

-- Cada suscripción (preapproval) de Mercado Pago pertenece como mucho a un negocio.
CREATE TABLE IF NOT EXISTS mp_preapprovals (
    preapproval_id TEXT PRIMARY KEY,
    business_id TEXT REFERENCES businesses(id) ON DELETE SET NULL,
    plan_id TEXT,
    mp_plan_id TEXT,
    payer_key TEXT,
    status TEXT,
    amount_cop INTEGER,
    has_trial INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_mp_preapprovals_business ON mp_preapprovals(business_id);

-- Una prueba gratis por negocio y por pagador (hash del id de pagador de Mercado Pago).
CREATE TABLE IF NOT EXISTS subscription_trials (
    business_id TEXT PRIMARY KEY REFERENCES businesses(id) ON DELETE CASCADE,
    payer_key TEXT UNIQUE,
    preapproval_id TEXT,
    plan_id TEXT NOT NULL,
    granted_at TEXT NOT NULL,
    ends_at TEXT NOT NULL
);

-- Registro de notificaciones recibidas (idempotencia y auditoría). No guarda datos de tarjeta.
CREATE TABLE IF NOT EXISTS mp_webhook_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    request_id TEXT,
    result TEXT NOT NULL,
    received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_mp_webhook_events_resource ON mp_webhook_events(resource_id, received_at DESC);
