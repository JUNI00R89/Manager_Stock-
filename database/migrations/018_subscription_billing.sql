-- Pasarela completa: gracia, cancelación, reembolsos, conciliación y correos.
-- cancelled_at: el propietario canceló la renovación (conserva lo pagado, sin días de gracia).
-- billing_day: día del mes en que se cobra; evita que el 31 se corra al 28 para siempre.
ALTER TABLE business_subscriptions ADD COLUMN cancelled_at TEXT;
ALTER TABLE business_subscriptions ADD COLUMN payment_failed_at TEXT;
ALTER TABLE business_subscriptions ADD COLUMN billing_day INTEGER;
ALTER TABLE subscription_payments ADD COLUMN refunded_at TEXT;

-- channel: link (plan del panel), card (suscripción propia) o payment (pago de un mes).
-- resolved_at: Mercado Pago ya respondió; mientras esté vacío no se inicia otro cobro.
ALTER TABLE subscription_checkout_intents ADD COLUMN channel TEXT NOT NULL DEFAULT 'link';
ALTER TABLE subscription_checkout_intents ADD COLUMN amount_cop INTEGER;
ALTER TABLE subscription_checkout_intents ADD COLUMN resolved_at TEXT;

-- deferred: el primer cobro es al terminar lo ya pagado. cancel_requested_at: hay que cancelarla
-- en Mercado Pago; se reintenta hasta lograrlo.
ALTER TABLE mp_preapprovals ADD COLUMN intent_id TEXT;
ALTER TABLE mp_preapprovals ADD COLUMN deferred INTEGER NOT NULL DEFAULT 0;
ALTER TABLE mp_preapprovals ADD COLUMN cancel_requested_at TEXT;
ALTER TABLE mp_preapprovals ADD COLUMN checked_at TEXT;
ALTER TABLE mp_preapprovals ADD COLUMN next_charge_at TEXT;

-- Cada pago de Mercado Pago, también los pendientes, rechazados y reembolsados. Sin datos de tarjeta.
CREATE TABLE IF NOT EXISTS mp_payments (
    payment_id TEXT NOT NULL PRIMARY KEY,
    business_id TEXT NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    plan_id TEXT NOT NULL,
    preapproval_id TEXT,
    amount_cop INTEGER NOT NULL DEFAULT 0,
    refunded_cop INTEGER NOT NULL DEFAULT 0,
    method TEXT,
    status TEXT NOT NULL,
    status_detail TEXT,
    ticket_url TEXT,
    review_note TEXT,
    refund_requested_at TEXT,
    refund_reason TEXT,
    refund_status TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    checked_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_mp_payments_business ON mp_payments(business_id, created_at DESC);

-- Correos por enviar. dedupe_key evita repetir el mismo aviso.
CREATE TABLE IF NOT EXISTS billing_emails (
    dedupe_key TEXT NOT NULL PRIMARY KEY,
    business_id TEXT NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    recipient TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    sent_at TEXT
);
