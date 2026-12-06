import { ReactNode, useEffect, useState } from 'react';
import { Link } from 'react-router';
import { Lock, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getPlanFeatures, type PlanFeature, type PlanFeaturesRecord } from '../services/dataService';
import { notifyPlanChanged, onPlanChanged } from '../services/planEvents';
import { FEATURE_LABELS, cheapestPlanWith } from '../utils/plans';
import { formatMoney as money } from '../utils/restaurantFormat';
import { Card } from './ui/card';
import { Button } from './ui/button';

/**
 * Plan vigente del negocio, compartido por toda la app (una sola consulta).
 * La API valida cada función (respuestas 402); esto solo cambia lo que se ve.
 */
let cached: PlanFeaturesRecord | null = null;
let inflight: Promise<PlanFeaturesRecord | null> | null = null;

function load(force = false): Promise<PlanFeaturesRecord | null> {
  if (cached && !force) return Promise.resolve(cached);
  if (!inflight || force) {
    inflight = getPlanFeatures()
      .then(result => (cached = result))
      .catch(() => null)
      .finally(() => {
        inflight = null;
      });
  }
  return inflight;
}

export function refreshPlanFeatures() {
  cached = null;
  notifyPlanChanged();
}

/** Solo para pruebas. */
export function resetPlanFeaturesCache() {
  cached = null;
  inflight = null;
}

export function usePlanFeatures() {
  const { user } = useAuth();
  const applies = Boolean(user && user.role !== 'superadmin' && user.businessId);
  const [plan, setPlan] = useState<PlanFeaturesRecord | null>(applies ? cached : null);
  useEffect(() => {
    if (!applies) return;
    let alive = true;
    const refresh = (force: boolean) =>
      void load(force).then(result => {
        if (alive && result) setPlan(result);
      });
    refresh(false);
    const stop = onPlanChanged(() => refresh(true));
    return () => {
      alive = false;
      stop();
    };
  }, [applies, user?.businessId]);
  const has = (feature: PlanFeature) => !applies || !plan || plan.features.includes(feature);
  return { plan: applies ? plan : null, has, readOnly: applies && plan !== null && !plan.inForce };
}

export function PlanLockedCard({ feature, compact = false }: { feature: PlanFeature; compact?: boolean }) {
  const needed = cheapestPlanWith(feature);
  const { user } = useAuth();
  return (
    <Card className={`mx-auto max-w-xl rounded-2xl border-dashed text-center ${compact ? 'p-5' : 'mt-10 p-8'}`}>
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--brand-primary)]/10 text-[var(--brand-primary)]">
        <Lock size={22} />
      </span>
      <h2 className="mt-4 text-xl font-bold text-foreground">{FEATURE_LABELS[feature]}</h2>
      <p className="mt-2 text-sm leading-6 text-muted-foreground">
        Esta función está incluida desde el plan <strong>{needed?.name ?? 'superior'}</strong>
        {needed ? ` (${money(needed.priceCOP)} / mes)` : ''}. Tus datos se conservan: al subir de plan vuelves a verla
        tal como la dejaste.
      </p>
      {user?.role === 'owner' ? (
        <Button asChild className="mt-5 rounded-xl">
          <Link to="/subscription">
            <Sparkles size={16} className="mr-2" />
            Ver planes
          </Link>
        </Button>
      ) : (
        <p className="mt-4 text-xs text-muted-foreground">Pide al propietario del negocio que cambie de plan.</p>
      )}
    </Card>
  );
}

/** Muestra la pantalla solo si el plan incluye la función; si no, explica qué plan la trae. */
export function PlanGate({ feature, children }: { feature: PlanFeature; children: ReactNode }) {
  const { has } = usePlanFeatures();
  return has(feature) ? <>{children}</> : <PlanLockedCard feature={feature} />;
}

/** Aviso fijo cuando el negocio no tiene plan vigente (solo lectura) o está en periodo de prueba. */
export function PlanStatusBanner() {
  const { plan, readOnly } = usePlanFeatures();
  const { user } = useAuth();
  if (!plan) return null;
  if (readOnly) {
    return (
      <div className="mb-4 flex flex-col gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 sm:flex-row sm:items-center sm:justify-between">
        <span>
          <strong>Tu negocio no tiene un plan activo.</strong> Puedes consultar tu información, pero no registrar ventas
          ni movimientos.
        </span>
        {user?.role === 'owner' && (
          <Link to="/subscription" className="shrink-0 font-semibold underline">
            Activar plan · 1 mes gratis en Emprendedor
          </Link>
        )}
      </div>
    );
  }
  const daysTo = (value?: string | null) =>
    value ? Math.max(0, Math.ceil((Date.parse(value) - Date.now()) / 86_400_000)) : 0;
  const inDays = (days: number) => (days <= 1 ? 'en menos de un día' : `en ${days} días`);
  const expiresSoon = !plan.mercadoPagoLinked && !plan.inGrace && !!plan.expiresAt && daysTo(plan.expiresAt) <= 5;
  if (plan.inGrace || plan.paymentFailedAt || expiresSoon) {
    const text = plan.inGrace
      ? `Tu plan venció y pasará a solo lectura ${inDays(daysTo(plan.graceEndsAt))}.`
      : plan.paymentFailedAt
        ? 'Tu banco rechazó el cobro del plan.'
        : `Tu plan ${plan.planName} termina ${inDays(daysTo(plan.expiresAt))}.`;
    const action = plan.mercadoPagoLinked ? 'Revisar el pago' : 'Renovar plan';
    return (
      <div className="mb-4 flex flex-col gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 sm:flex-row sm:items-center sm:justify-between">
        <strong>{text}</strong>
        {user?.role === 'owner' && (
          <Link to="/subscription" className="shrink-0 font-semibold underline">
            {action}
          </Link>
        )}
      </div>
    );
  }
  if (plan.onTrial && plan.trialEndsAt) {
    const days = Math.max(0, Math.ceil((Date.parse(plan.trialEndsAt) - Date.now()) / 86_400_000));
    return (
      <div className="mb-4 rounded-xl border border-sky-200 bg-sky-50 px-4 py-2 text-sm text-sky-900">
        Prueba gratis del plan {plan.planName}: {days === 1 ? 'queda 1 día' : `quedan ${days} días`}.{' '}
        {plan.mercadoPagoLinked && 'Después, Mercado Pago cobra automáticamente cada mes.'}
      </div>
    );
  }
  return null;
}
