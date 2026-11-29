-- Pasarela propia (Checkout Bricks): suscripciones creadas por el backend con el
-- formulario incrustado. Para ellas el plan se toma de esta fila, no de un plan del panel.
ALTER TABLE mp_preapprovals ADD COLUMN created_here INTEGER NOT NULL DEFAULT 0;
