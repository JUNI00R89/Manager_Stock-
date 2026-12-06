import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router';
import { CardPayment, Payment, initMercadoPago } from '@mercadopago/sdk-react';
import {
  ArrowLeft,
  CalendarCheck,
  CreditCard,
  Landmark,
  LoaderCircle,
  Lock,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import { toast } from 'sonner';
import { Layout } from '../components/Layout';
import { Card } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { useAuth } from '../context/AuthContext';
import { PsePayerDialog } from '../components/PsePayerDialog';
import { refreshPlanFeatures } from '../components/PlanGate';
import {
  ApiError,
  changeSubscriptionCard,
  getBusinessSubscription,
  getCheckoutConfig,
  payOneMonth,
  refreshSubscription,
  subscribeWithCard,
  type BusinessSubscriptionRecord,
  type CheckoutConfigRecord,
  type PaidPlanId,
} from '../services/dataService';
import { toOneTimePayment, safeRedirectUrl } from '../utils/checkout';
import { toastError } from '../utils/notifications';
import { formatMoney as money } from '../utils/restaurantFormat';

type Mode = 'card' | 'other';
type PsePayer = Parameters<Parameters<typeof PsePayerDialog>[0]['onSubmit']>[0];
const PAID: PaidPlanId[] = ['entrepreneur', 'business', 'enterprise'];
let initializedKey: string | null = null;

/** Colores de la marca para los formularios de Mercado Pago (mismo look que el resto de la app). */
function brandColor(): string {
  if (typeof window === 'undefined') return '#f97316';
  const value = getComputedStyle(document.documentElement).getPropertyValue('--brand-primary').trim();
  return /^#[0-9a-f]{3,8}$/i.test(value) ? value : '#f97316';
}

function formatDay(value: string) {
  return new Date(value).toLocaleDateString('es-CO', { day: 'numeric', month: 'long', year: 'numeric' });
}

export function SubscriptionCheckout() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const planId = (PAID.includes(params.get('plan') as PaidPlanId) ? params.get('plan') : 'entrepreneur') as PaidPlanId;
  // ?cambiar=tarjeta: solo cambia la tarjeta de los próximos cobros.
  const changingCard = params.get('cambiar') === 'tarjeta';
  const [current, setCurrent] = useState<BusinessSubscriptionRecord | null>(null);
  const [config, setConfig] = useState<CheckoutConfigRecord | null>(null);
  const [mode, setMode] = useState<Mode>('card');
  const [useTrial, setUseTrial] = useState(true);
  const [brickKey, setBrickKey] = useState(0);
  const [sdkReady, setSdkReady] = useState(false);
  // Mientras se piden los datos de PSE, el pago espera esta respuesta (null = canceló).
  const [askPse, setAskPse] = useState<((payer: PsePayer | null) => void) | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [brickState, setBrickState] = useState<'loading' | 'ready' | 'error'>('loading');

  useEffect(() => {
    Promise.all([getCheckoutConfig(), getBusinessSubscription()])
      .then(([result, subscription]) => {
        setCurrent(subscription);
        setConfig(result);
        setUseTrial(result.trialAvailable);
        if (result.enabled && result.publicKey && initializedKey !== result.publicKey) {
          initMercadoPago(result.publicKey, { locale: 'es-CO' });
          initializedKey = result.publicKey;
        }
        setSdkReady(Boolean(result.enabled && result.publicKey));
      })
      .catch(error => toastError(error, 'No se pudo preparar el pago.'));
  }, []);

  const plan = config?.plans.find(item => item.id === planId);
  const trial = Boolean(plan?.trialDays && useTrial && mode === 'card' && !changingCard);
  const samePlan = Boolean(current?.inForce && current.plan.id === planId);
  // Ya pagó este mes: la tarjeta empieza a cobrar cuando termine.
  const firstCharge = samePlan && !current?.inGrace && current?.expiresAt ? formatDay(current.expiresAt) : null;
  const amount = plan?.priceCOP ?? 0;
  const customization = useMemo(
    () => ({ visual: { style: { theme: 'default' as const, customVariables: { baseColor: brandColor() } } } }),
    [],
  );

  const finish = (message: string) => {
    refreshPlanFeatures();
    setDone(message);
    toast.success(message);
  };

  // El primer cobro se aprueba en segundos: se consulta hasta verlo, sin depender del aviso de Mercado Pago.
  const waitForFirstCharge = async () => {
    for (const delay of [3000, 5000, 10000, 20000]) {
      await new Promise(resolve => window.setTimeout(resolve, delay));
      const updated = await refreshSubscription().catch(() => null);
      if (updated?.inForce && updated.plan.id === planId) {
        finish(`Pago confirmado. Plan ${updated.plan.name} activo con renovación automática.`);
        return;
      }
    }
  };

  const onCard = async (formData: { token: string; payer?: { email?: string } }) => {
    try {
      if (changingCard) {
        await changeSubscriptionCard(formData.token);
        finish('Tarjeta cambiada. La usaremos en los próximos cobros.');
        return;
      }
      const result = await subscribeWithCard({
        planId,
        cardTokenId: formData.token,
        payerEmail: formData.payer?.email || user?.email || '',
        useTrial: trial,
      });
      finish(
        result.mercadoPagoResult === 'trial_started'
          ? `¡Listo! Empezó tu mes gratis del plan ${result.plan.name}. El primer cobro será en 30 días.`
          : result.mercadoPagoResult === 'payment_applied'
            ? `Pago confirmado. Plan ${result.plan.name} activo con renovación automática.`
            : result.mercadoPagoResult === 'renewal_scheduled'
              ? `Renovación automática activada. El primer cobro será el ${firstCharge ?? 'día del vencimiento'}.`
              : 'Suscripción creada. El plan se activa en cuanto Mercado Pago confirme el primer cobro (normalmente segundos).',
      );
      if (result.mercadoPagoResult === 'awaiting_payment') void waitForFirstCharge();
    } catch (error) {
      if (error instanceof ApiError && error.code === 'TRIAL_ALREADY_USED') {
        setUseTrial(false);
        setBrickState('loading');
        setBrickKey(key => key + 1); // el token de la tarjeta es de un solo uso: se vuelve a pedir
      }
      toastError(error, 'No se pudo crear la suscripción.');
      throw error; // el formulario de Mercado Pago muestra su estado de error
    }
  };

  const onOther = async ({
    formData,
    selectedPaymentMethod,
  }: {
    formData: unknown;
    selectedPaymentMethod?: string;
  }) => {
    const form = toOneTimePayment(formData, selectedPaymentMethod);
    if (!form) {
      toast.error('Faltan datos del pago. Revisa el formulario.');
      throw new Error('invalid form');
    }
    if (form.payment_method_id === 'pse') {
      const payer = await new Promise<PsePayer | null>(resolve => setAskPse(() => resolve));
      setAskPse(null);
      if (!payer) throw new Error('cancelled');
      Object.assign(form.payer, payer);
    }
    try {
      const result = await payOneMonth(planId, form);
      if (result.mercadoPagoResult === 'payment_applied') {
        finish(`Pago aprobado. Plan ${result.plan.name} activo hasta el ${formatDay(result.expiresAt!)}.`);
        return;
      }
      const redirect = safeRedirectUrl(result.redirectUrl);
      if (redirect) {
        toast.info('Te llevamos a tu banco / comprobante para completar el pago…');
        window.location.assign(redirect);
        return;
      }
      finish('Pago en proceso. Te avisaremos cuando Mercado Pago lo confirme.');
    } catch (error) {
      toastError(error, 'No se pudo procesar el pago.');
      throw error;
    }
  };

  return (
    <Layout>
      <main className="mx-auto max-w-5xl space-y-6">
        <Button asChild variant="ghost" className="rounded-xl">
          <Link to="/subscription">
            <ArrowLeft size={16} className="mr-2" />
            Volver a planes
          </Link>
        </Button>

        <header>
          <p className="text-xs font-bold uppercase tracking-[.2em] text-[var(--brand-primary)]">Pago seguro</p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight text-foreground">
            {changingCard ? 'Cambiar tarjeta' : `Plan ${plan?.name ?? '…'} · ${money(amount)} / mes`}
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Procesado por Mercado Pago. Los datos de tu tarjeta o banco van directo a Mercado Pago; Manager Stock nunca
            los ve ni los guarda.
          </p>
        </header>

        {done ? (
          <Card className="rounded-2xl p-8 text-center">
            <ShieldCheck className="mx-auto text-emerald-600" size={40} />
            <h2 className="mt-3 text-xl font-bold">{done}</h2>
            <Button className="mt-6 rounded-xl" onClick={() => navigate('/dashboard')}>
              Ir al inicio
            </Button>
          </Card>
        ) : !config ? (
          <Card className="flex items-center justify-center gap-3 rounded-2xl p-10 text-muted-foreground">
            <LoaderCircle className="animate-spin" size={18} /> Preparando el pago…
          </Card>
        ) : !sdkReady ? (
          <Card className="rounded-2xl p-8 text-center text-sm text-muted-foreground">
            <Lock className="mx-auto mb-3" />
            El pago en línea aún no está activo. Escríbenos desde Soporte y activamos tu plan.
          </Card>
        ) : (
          <div className={changingCard ? 'mx-auto max-w-xl' : 'grid gap-6 lg:grid-cols-[280px_1fr]'}>
            <div className={changingCard ? 'hidden' : 'space-y-3'}>
              <button
                type="button"
                onClick={() => {
                  setMode('card');
                  setBrickState('loading');
                }}
                className={`w-full rounded-2xl border p-4 text-left transition ${mode === 'card' ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)]/5' : 'border-border hover:bg-muted/50'}`}
              >
                <span className="flex items-center gap-2 font-semibold">
                  <CreditCard size={18} /> Tarjeta
                  {plan?.trialDays && config.trialAvailable && useTrial ? (
                    <Badge className="ml-auto bg-emerald-600 text-white">1 mes gratis</Badge>
                  ) : null}
                </span>
                <span className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
                  <RefreshCw size={12} /> Renovación automática cada mes. Cancelas cuando quieras.
                </span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('other');
                  setBrickState('loading');
                }}
                className={`w-full rounded-2xl border p-4 text-left transition ${mode === 'other' ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)]/5' : 'border-border hover:bg-muted/50'}`}
              >
                <span className="flex items-center gap-2 font-semibold">
                  <Landmark size={18} /> PSE, Efecty y más
                </span>
                <span className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
                  <CalendarCheck size={12} /> Pagas 1 mes. Bancos (Nequi incluido por PSE), Efecty o tarjeta.
                </span>
              </button>
              <p className="px-1 text-xs leading-5 text-muted-foreground">
                {mode === 'card'
                  ? trial
                    ? 'Hoy no se cobra nada: Mercado Pago valida la tarjeta y el primer cobro es en 30 días.'
                    : firstCharge
                      ? `Hoy no se cobra nada: el primer cobro es el ${firstCharge}, cuando termina lo que ya pagaste.`
                      : 'Se cobra hoy y luego cada mes automáticamente.'
                  : 'Este pago no se renueva solo: te avisaremos antes del vencimiento para pagar el siguiente mes.'}
              </p>
              {current?.inForce && !samePlan && (
                <p className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs leading-5 text-amber-900">
                  El plan {plan?.name} empieza apenas se apruebe el pago.{' '}
                  {current.onTrial
                    ? 'El mes gratis termina ahí.'
                    : `Los días que ya pagaste del plan ${current.plan.name} se suman a tu nuevo mes.`}
                </p>
              )}
            </div>

            <Card className="rounded-2xl p-4 sm:p-6">
              {brickState !== 'ready' && (
                <div className="flex min-h-40 flex-col items-center justify-center gap-2 text-center text-sm text-muted-foreground">
                  {brickState === 'loading' ? (
                    <>
                      <LoaderCircle className="animate-spin" size={20} />
                      Cargando el formulario seguro de Mercado Pago…
                    </>
                  ) : (
                    <>
                      <Lock size={20} />
                      No se pudo cargar el formulario de pago. Revisa tu conexión y recarga la página.
                    </>
                  )}
                </div>
              )}
              {mode === 'card' ? (
                <CardPayment
                  key={`card-${brickKey}-${planId}`}
                  locale="es-CO"
                  initialization={{ amount, payer: user?.email ? { email: user.email } : undefined }}
                  customization={{ ...customization, paymentMethods: { maxInstallments: 1 } }}
                  onSubmit={onCard}
                  onReady={() => setBrickState('ready')}
                  onError={() => setBrickState(state => (state === 'ready' ? state : 'error'))}
                />
              ) : (
                <Payment
                  key={`other-${planId}`}
                  locale="es-CO"
                  initialization={{ amount, payer: user?.email ? { email: user.email } : undefined }}
                  customization={{
                    ...customization,
                    paymentMethods: {
                      bankTransfer: 'all',
                      ticket: 'all',
                      creditCard: 'all',
                      debitCard: 'all',
                      maxInstallments: 1,
                    },
                  }}
                  onSubmit={onOther}
                  onReady={() => setBrickState('ready')}
                  onError={() => setBrickState(state => (state === 'ready' ? state : 'error'))}
                />
              )}
            </Card>
          </div>
        )}
        <PsePayerDialog open={askPse !== null} onCancel={() => askPse?.(null)} onSubmit={payer => askPse?.(payer)} />
      </main>
    </Layout>
  );
}
