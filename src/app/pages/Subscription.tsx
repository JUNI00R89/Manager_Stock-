import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router';
import { Layout } from '../components/Layout';
import { Card } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import {
  Check,
  Crown,
  Gift,
  LoaderCircle,
  Lock,
  RefreshCw,
  ShieldCheck,
  Users,
  Package,
  CreditCard,
  X,
} from 'lucide-react';
import { toast } from 'sonner';
import { toastError } from '../utils/notifications';
import {
  confirmMercadoPagoReturn,
  getCheckoutConfig,
  getBusinessSubscription,
  getSubscriptionPlans,
  refreshSubscription,
  selectSubscriptionPlan,
  type BusinessSubscriptionRecord,
  type PaidPlanId,
  type PlanFeature,
  type SubscriptionPlanRecord,
} from '../services/dataService';
import { PaymentHistory, SubscriptionActions } from '../components/SubscriptionManager';
import { refreshPlanFeatures } from '../components/PlanGate';
import { FEATURE_LABELS, PLAN_CATALOG, preapprovalIdFromSearch, safeCheckoutUrl } from '../utils/plans';
import { formatMoney as money } from '../utils/restaurantFormat';
import { asPaidPlan, forgetChosenPlan } from '../utils/chosenPlan';

function formatDay(value: string) {
  return new Date(value).toLocaleDateString('es-CO', { day: 'numeric', month: 'long', year: 'numeric' });
}

/** Orden de la tabla comparativa: primero lo que todos tienen, luego lo que distingue a cada plan. */
const COMPARISON: PlanFeature[] = [
  'pos',
  'inventory',
  'catalog',
  'customers',
  'suppliers',
  'cash',
  'reports_basic',
  'custom_roles',
  'product_import',
  'purchasing',
  'transfers',
  'inventory_counts',
  'audit_log',
  'priority_support',
];

const TAGLINES: Record<string, string> = {
  entrepreneur: 'Para empezar a vender con orden',
  business: 'Para equipos que compran y reponen',
  enterprise: 'Para varias bodegas y control total',
};

function statusLabel(subscription: BusinessSubscriptionRecord) {
  if (!subscription.inForce) return subscription.status === 'expired' ? 'Vencido' : 'Sin plan';
  if (subscription.inGrace) return 'Vencido · en días de gracia';
  if (subscription.cancelledAt) return 'Renovación cancelada';
  if (subscription.onTrial) return 'Prueba gratis';
  if (subscription.status === 'pending_payment') return 'Cambio pendiente';
  return 'Activo';
}

function PendingPayment({ subscription }: { subscription: BusinessSubscriptionRecord }) {
  const pending = subscription.pendingPlan!;
  return (
    <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
      Solicitud pendiente: <strong>{pending.name}</strong> · {money(pending.priceCOP)} / mes.{' '}
      {subscription.inForce
        ? `Conservas el plan ${subscription.plan.name}${subscription.expiresAt ? ` hasta el ${formatDay(subscription.expiresAt)}` : ''} mientras se confirma el pago.`
        : 'El plan se activa en cuanto Mercado Pago confirme la suscripción (normalmente en segundos).'}{' '}
      Si ya pagaste y no se activa, escríbenos desde Soporte con el comprobante.
    </div>
  );
}

export function Subscription() {
  const [plans, setPlans] = useState<SubscriptionPlanRecord[]>([]);
  const [subscription, setSubscription] = useState<BusinessSubscriptionRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyPlan, setBusyPlan] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const confirmedRef = useRef(false);
  const [checkoutEnabled, setCheckoutEnabled] = useState(false);
  const navigate = useNavigate();
  // Cambia para que el historial de pagos se vuelva a leer.
  const [version, setVersion] = useState(0);
  const applyChange = useCallback((updated?: BusinessSubscriptionRecord) => {
    if (updated) setSubscription(updated);
    setVersion(value => value + 1);
    refreshPlanFeatures();
  }, []);

  // Plan que eligió en la página de inicio antes de registrarse (?plan=...).
  const [params, setParams] = useSearchParams();
  const chosenId = asPaidPlan(params.get('plan'));
  const chosen = plans.find(plan => plan.id === chosenId);
  const alreadyChosen =
    !!chosen &&
    !!subscription &&
    (subscription.pendingPlan?.id === chosen.id ||
      (subscription.plan.id === chosen.id && subscription.status === 'active'));
  const forgetChosen = () => setParams({}, { replace: true });
  useEffect(() => {
    if (chosenId) forgetChosenPlan(); // ya llegó aquí: no volver a redirigir
  }, [chosenId]);
  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [available, current] = await Promise.all([getSubscriptionPlans(), getBusinessSubscription()]);
      setPlans(available.length ? available : PLAN_CATALOG);
      setSubscription(current);
    } catch (error) {
      toastError(error, 'No se pudo consultar la suscripción.');
    } finally {
      setLoading(false);
    }
  }, []);

  // Al volver de Mercado Pago llega ?preapproval_id=...: el backend lo verifica en la API de Mercado Pago.
  useEffect(() => {
    getCheckoutConfig()
      .then(result => setCheckoutEnabled(result.enabled))
      .catch(() => setCheckoutEnabled(false));
    // Vuelta desde el banco (PSE): el webhook confirma el pago en segundos.
    if (new URLSearchParams(window.location.search).get('pago') === 'pendiente') {
      window.history.replaceState(null, '', window.location.pathname);
      toast.info('Estamos confirmando tu pago con Mercado Pago. Tu plan se activa apenas se apruebe.');
      const timers = [2000, 8000, 20000, 45000].map(delay =>
        window.setTimeout(() => {
          refreshSubscription()
            .then(applyChange)
            .catch(() => undefined); // se reintenta; el aviso de Mercado Pago también lo activa
        }, delay),
      );
      return () => timers.forEach(window.clearTimeout);
    }
  }, [applyChange]);

  const refreshNow = async () => {
    setLoading(true);
    try {
      applyChange(await refreshSubscription());
    } catch (error) {
      toastError(error, 'No se pudo consultar Mercado Pago.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const preapprovalId = preapprovalIdFromSearch(window.location.search);
    if (!preapprovalId || confirmedRef.current) {
      void load();
      return;
    }
    confirmedRef.current = true;
    window.history.replaceState(null, '', window.location.pathname);
    setConfirming(true);
    confirmMercadoPagoReturn(preapprovalId)
      .then(result => {
        setSubscription(result);
        refreshPlanFeatures();
        if (result.mercadoPagoResult === 'trial_started')
          toast.success(`¡Listo! Empezó tu mes gratis del plan ${result.plan.name}.`);
        else if (result.mercadoPagoResult === 'payment_applied')
          toast.success(`Pago confirmado. Plan ${result.plan.name} activo.`);
        else toast.info('Recibimos tu suscripción. El plan se activa cuando Mercado Pago confirme el primer cobro.');
      })
      .catch(error => toastError(error, 'No se pudo confirmar el pago. Si ya pagaste, se activará automáticamente.'))
      .finally(() => {
        setConfirming(false);
        void load();
      });
  }, [load]);

  const selectPlan = async (plan: SubscriptionPlanRecord) => {
    if (plan.id === 'none') return;
    // Pasarela propia: el pago se hace dentro de Manager Stock con los formularios de Mercado Pago.
    if (checkoutEnabled) {
      navigate(`/subscription/checkout?plan=${plan.id}`);
      return;
    }
    setBusyPlan(plan.id);
    try {
      const result = await selectSubscriptionPlan(plan.id as PaidPlanId);
      setSubscription(result);
      if (plan.id === chosenId) forgetChosen();
      const url = safeCheckoutUrl(result.checkoutUrl);
      if (url) {
        toast.info('Te llevamos a Mercado Pago para completar la suscripción de forma segura…');
        window.location.assign(url);
        return;
      }
      toast.info(
        `Solicitud registrada para el plan ${plan.name}. El equipo de Manager Stock te indicará cómo pagar; mientras tanto conservas tu plan actual.`,
      );
    } catch (error) {
      toastError(error, 'No se pudo iniciar el pago.');
    } finally {
      setBusyPlan(null);
    }
  };

  const current = subscription?.inForce ? subscription.plan.id : null;
  const paidPlans = plans.filter(plan => plan.id !== 'none');

  return (
    <Layout>
      <main className="mx-auto max-w-7xl space-y-8">
        <header className="text-center">
          <p className="text-xs font-bold uppercase tracking-[.2em] text-[var(--brand-primary)]">
            Planes transparentes
          </p>
          <h1 className="mt-3 text-3xl font-bold tracking-tight text-foreground sm:text-4xl">Planes y suscripciones</h1>
          <p className="mx-auto mt-3 max-w-2xl text-sm leading-6 text-muted-foreground">
            Pagas con Mercado Pago y se cobra automáticamente cada mes; cancelas cuando quieras. El plan Emprendedor
            incluye <strong>1 mes gratis</strong> la primera vez.
          </p>
        </header>

        {confirming && (
          <Card className="flex items-center justify-center gap-3 rounded-2xl p-5 text-sm text-muted-foreground">
            <LoaderCircle className="animate-spin" size={18} />
            Verificando tu suscripción con Mercado Pago…
          </Card>
        )}

        {chosen && !alreadyChosen && (
          <Card className="rounded-2xl border-[var(--brand-primary)] p-5 shadow-lg sm:p-6">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Plan que elegiste</p>
                <h2 className="text-2xl font-bold text-foreground">
                  {chosen.name} · {money(chosen.priceCOP)} / mes
                </h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  {chosen.trialDays && subscription?.trialAvailable !== false
                    ? 'Actívalo para registrar ventas y movimientos. Incluye 1 mes gratis la primera vez.'
                    : 'Actívalo para registrar ventas y movimientos. Mientras tanto puedes consultar tu información.'}
                </p>
              </div>
              <div className="flex shrink-0 flex-col gap-2 sm:items-end">
                <Button className="rounded-xl" disabled={busyPlan !== null} onClick={() => void selectPlan(chosen)}>
                  {busyPlan === chosen.id ? (
                    <LoaderCircle className="mr-2 animate-spin" size={16} />
                  ) : (
                    <CreditCard size={16} className="mr-2" />
                  )}
                  Activar {chosen.name}
                </Button>
                <Button variant="ghost" size="sm" className="text-muted-foreground" onClick={forgetChosen}>
                  Ahora no
                </Button>
              </div>
            </div>
          </Card>
        )}
        {subscription && (
          <Card className="rounded-2xl border-[var(--brand-primary)]/20 bg-[var(--brand-primary)]/5 p-5 sm:p-6">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-4">
                <span className="rounded-2xl bg-[var(--brand-primary)]/10 p-3 text-[var(--brand-primary)]">
                  {subscription.inForce ? <Crown size={24} /> : <Lock size={24} />}
                </span>
                <div>
                  <p className="text-sm text-muted-foreground">Plan aplicado</p>
                  <h2 className="text-2xl font-bold text-foreground">{subscription.plan.name}</h2>
                  {subscription.inForce ? (
                    <p className="mt-1 text-sm text-muted-foreground">
                      {money(subscription.plan.priceCOP)} / mes · {subscription.plan.maxUsers} usuarios ·{' '}
                      {subscription.plan.maxProducts.toLocaleString('es-CO')} productos
                    </p>
                  ) : (
                    <p className="mt-1 text-sm text-muted-foreground">
                      Modo solo lectura: consulta tu información, pero activa un plan para registrar operaciones.
                    </p>
                  )}
                  {subscription.onTrial && subscription.trialEndsAt ? (
                    <p className="mt-1 text-sm font-medium text-foreground">
                      Prueba gratis hasta el {formatDay(subscription.trialEndsAt)}
                      {subscription.mercadoPagoLinked ? `; luego ${money(subscription.plan.priceCOP)} / mes.` : '.'}
                    </p>
                  ) : subscription.inForce && subscription.expiresAt ? (
                    <p className="mt-1 text-sm font-medium text-foreground">
                      {subscription.inGrace
                        ? 'Venció'
                        : subscription.mercadoPagoLinked
                          ? 'Próximo cobro'
                          : 'Vigente hasta'}{' '}
                      el {formatDay(subscription.expiresAt)}
                    </p>
                  ) : null}
                </div>
              </div>
              <div className="flex flex-col items-start gap-2 sm:items-end">
                <Badge variant={subscription.inForce ? 'default' : 'secondary'}>{statusLabel(subscription)}</Badge>
                {subscription.mercadoPagoLinked && (
                  <span className="text-xs text-muted-foreground">Renovación automática con Mercado Pago</span>
                )}
              </div>
            </div>
            {subscription.status === 'pending_payment' && subscription.pendingPlan && (
              <PendingPayment subscription={subscription} />
            )}
            <SubscriptionActions subscription={subscription} checkoutEnabled={checkoutEnabled} onChange={applyChange} />
          </Card>
        )}

        <div className="grid gap-5 md:grid-cols-3">
          {loading && !paidPlans.length ? (
            <Card className="col-span-full flex items-center justify-center gap-3 p-10 text-muted-foreground">
              <LoaderCircle className="animate-spin" />
              Cargando planes…
            </Card>
          ) : (
            paidPlans.map((plan, index) => {
              const previous = index > 0 ? paidPlans[index - 1] : null;
              const isCurrent = current === plan.id;
              const trial = plan.trialDays && subscription?.trialAvailable !== false ? plan.trialDays : 0;
              const recommended = plan.id === 'business';
              const lockedSameLinked = isCurrent && subscription?.mercadoPagoLinked;
              return (
                <Card
                  key={plan.id}
                  className={`relative flex flex-col rounded-2xl p-5 sm:p-6 ${recommended ? 'border-[var(--brand-primary)] shadow-lg' : ''}`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h2 className="text-xl font-bold text-foreground">{plan.name}</h2>
                      <p className="mt-1 text-xs text-muted-foreground">{TAGLINES[plan.id]}</p>
                    </div>
                    {trial ? (
                      <Badge className="bg-emerald-600 text-white">
                        <Gift size={12} className="mr-1" />1 mes gratis
                      </Badge>
                    ) : recommended ? (
                      <Badge>Recomendado</Badge>
                    ) : null}
                  </div>
                  <p className="mt-6 text-3xl font-bold text-foreground">
                    {money(plan.priceCOP)}
                    <span className="text-sm font-medium text-muted-foreground"> / mes</span>
                  </p>
                  {trial ? (
                    <p className="mt-1 text-xs text-muted-foreground">
                      $0 los primeros {trial} días. Mercado Pago pide tu tarjeta y cobra desde el segundo mes.
                    </p>
                  ) : null}
                  <div className="mt-5 space-y-3">
                    <p className="flex items-start gap-2 text-sm text-muted-foreground">
                      <Users size={16} className="mt-0.5 shrink-0" />
                      Hasta {plan.maxUsers} usuarios (incluye propietario)
                    </p>
                    <p className="flex items-start gap-2 text-sm text-muted-foreground">
                      <Package size={16} className="mt-0.5 shrink-0" />
                      Hasta {plan.maxProducts.toLocaleString('es-CO')} productos activos
                    </p>
                    {(plan.features ?? [])
                      .filter(feature => !previous?.features?.includes(feature))
                      .map(feature => (
                        <p key={feature} className="flex items-start gap-2 text-sm text-muted-foreground">
                          <Check size={16} className="mt-0.5 shrink-0 text-emerald-600" />
                          {FEATURE_LABELS[feature]}
                        </p>
                      ))}
                    {previous && (
                      <p className="flex items-start gap-2 text-sm text-muted-foreground">
                        <Check size={16} className="mt-0.5 shrink-0 text-emerald-600" />
                        Todo lo del plan {previous.name}
                      </p>
                    )}
                  </div>
                  <div className="mt-auto pt-6">
                    <Button
                      className="w-full rounded-xl"
                      variant={isCurrent ? 'outline' : 'default'}
                      disabled={loading || confirming || busyPlan !== null || Boolean(lockedSameLinked)}
                      onClick={() => void selectPlan(plan)}
                    >
                      {busyPlan === plan.id ? (
                        <LoaderCircle className="mr-2 animate-spin" size={16} />
                      ) : (
                        <CreditCard size={16} className="mr-2" />
                      )}
                      {lockedSameLinked
                        ? 'Plan actual'
                        : isCurrent
                          ? 'Renovar plan'
                          : trial
                            ? 'Empezar mes gratis'
                            : current
                              ? `Cambiar a ${plan.name}`
                              : `Suscribirme a ${plan.name}`}
                    </Button>
                  </div>
                </Card>
              );
            })
          )}
        </div>

        <PaymentHistory version={version} onChange={applyChange} />

        <Card className="overflow-x-auto rounded-2xl p-5 sm:p-6">
          <h3 className="font-semibold text-foreground">Qué incluye cada plan</h3>
          <table className="mt-4 w-full min-w-[520px] text-sm">
            <thead>
              <tr className="text-left text-muted-foreground">
                <th className="py-2 pr-4 font-medium">Función</th>
                {paidPlans.map(plan => (
                  <th key={plan.id} className="px-2 py-2 text-center font-medium">
                    {plan.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr className="border-t border-border/60">
                <td className="py-2 pr-4">Usuarios / productos</td>
                {paidPlans.map(plan => (
                  <td key={plan.id} className="px-2 py-2 text-center">
                    {plan.maxUsers} / {plan.maxProducts.toLocaleString('es-CO')}
                  </td>
                ))}
              </tr>
              {COMPARISON.map(feature => (
                <tr key={feature} className="border-t border-border/60">
                  <td className="py-2 pr-4">{FEATURE_LABELS[feature]}</td>
                  {paidPlans.map(plan => (
                    <td key={plan.id} className="px-2 py-2 text-center">
                      {plan.features?.includes(feature) ? (
                        <Check size={16} className="mx-auto text-emerald-600" aria-label="Incluido" />
                      ) : (
                        <X size={16} className="mx-auto text-muted-foreground/50" aria-label="No incluido" />
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        <Card className="rounded-2xl p-5 sm:p-6">
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 text-[var(--brand-primary)]" size={22} />
            <div>
              <h3 className="font-semibold text-foreground">Pagos seguros</h3>
              <p className="mt-1 text-sm leading-6 text-muted-foreground">
                Los datos de tu tarjeta los maneja Mercado Pago; Manager Stock nunca los ve ni los guarda. Cada cobro se
                verifica directamente con Mercado Pago antes de activar o renovar el plan. Si cambias de plan, la
                suscripción anterior se cancela para que no se cobre dos veces. Si el plan vence, tu información se
                conserva en modo solo lectura hasta que lo renueves.
              </p>
            </div>
            <Button
              variant="outline"
              onClick={() => void refreshNow()}
              disabled={loading}
              className="ml-auto shrink-0 rounded-xl"
              aria-label="Actualizar"
            >
              <RefreshCw size={15} />
            </Button>
          </div>
        </Card>
      </main>
    </Layout>
  );
}
