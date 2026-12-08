import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { CreditCard, ExternalLink, Receipt, RefreshCw, XCircle } from 'lucide-react';
import { toast } from 'sonner';
import {
  cancelPendingSubscription,
  cancelSubscription,
  getSubscriptionPayments,
  requestSubscriptionRefund,
  type BusinessSubscriptionRecord,
  type PaymentHistoryRecord,
} from '../services/dataService';
import { toastError } from '../utils/notifications';
import { safeRedirectUrl } from '../utils/checkout';
import { canRefund, paymentMethodLabel, paymentStatusLabel, shortDate } from '../utils/payments';
import { formatMoney as money } from '../utils/restaurantFormat';
import { ConfirmActionDialog } from './ConfirmActionDialog';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Card } from './ui/card';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from './ui/dialog';
import { Textarea } from './ui/textarea';

type OnChange = (updated?: BusinessSubscriptionRecord) => void;

/** Avisos y acciones del plan actual: cambiar tarjeta, cancelar, reactivar o descartar un cambio sin terminar. */
export function SubscriptionActions({
  subscription,
  checkoutEnabled,
  onChange,
}: {
  subscription: BusinessSubscriptionRecord;
  checkoutEnabled: boolean;
  onChange: OnChange;
}) {
  const [confirm, setConfirm] = useState<'renewal' | 'pending' | null>(null);
  const until = shortDate(subscription.expiresAt);
  const linked = Boolean(subscription.mercadoPagoLinked);
  const canReactivate = checkoutEnabled && subscription.inForce && !linked;

  const run = async (work: () => Promise<BusinessSubscriptionRecord>, message: string) => {
    try {
      onChange(await work());
      toast.success(message);
    } catch (error) {
      toastError(error, 'No se pudo completar la cancelación.');
      throw error;
    }
  };

  const notice = subscription.inGrace
    ? `Tu plan venció el ${until}. Sigue funcionando hasta el ${shortDate(subscription.graceEndsAt ?? null)} mientras entra el pago.`
    : subscription.paymentFailedAt
      ? 'Tu banco rechazó el último cobro. Cambia la tarjeta o revisa el cupo para no perder el servicio.'
      : subscription.cancelledAt
        ? `Cancelaste la renovación: no habrá más cobros y puedes usar el plan hasta el ${until}.`
        : null;

  const hasActions = linked || canReactivate || subscription.pendingPlan;
  if (!notice && !hasActions) return null;
  return (
    <div className="mt-4 space-y-3 border-t border-border/60 pt-4">
      {notice && <p className="text-sm font-medium text-foreground">{notice}</p>}
      <div className="flex flex-wrap gap-2">
        {linked && checkoutEnabled && (
          <Button asChild variant="outline" size="sm" className="rounded-xl">
            <Link to={`/subscription/checkout?plan=${subscription.plan.id}&cambiar=tarjeta`}>
              <CreditCard size={15} className="mr-2" />
              Cambiar tarjeta
            </Link>
          </Button>
        )}
        {canReactivate && (
          <Button asChild variant="outline" size="sm" className="rounded-xl">
            <Link to={`/subscription/checkout?plan=${subscription.plan.id}`}>
              <RefreshCw size={15} className="mr-2" />
              Activar renovación automática
            </Link>
          </Button>
        )}
        {subscription.pendingPlan && (
          <Button variant="ghost" size="sm" className="rounded-xl" onClick={() => setConfirm('pending')}>
            Descartar solicitud
          </Button>
        )}
        {linked && (
          <Button
            variant="ghost"
            size="sm"
            className="rounded-xl text-muted-foreground"
            onClick={() => setConfirm('renewal')}
          >
            <XCircle size={15} className="mr-2" />
            Cancelar renovación
          </Button>
        )}
      </div>
      <ConfirmActionDialog
        open={confirm === 'renewal'}
        onOpenChange={open => !open && setConfirm(null)}
        title="¿Cancelar la renovación automática?"
        description={
          subscription.inForce && !subscription.inGrace
            ? `No se harán más cobros. Puedes usar el plan ${subscription.plan.name} hasta el ${until}; después tu negocio queda en solo lectura y tus datos se conservan.`
            : 'No se harán más cobros. Como tu plan ya venció, tu negocio queda en solo lectura de inmediato y tus datos se conservan.'
        }
        confirmLabel="Cancelar renovación"
        cancelLabel="Seguir con mi plan"
        destructive
        onConfirm={() => run(cancelSubscription, 'Renovación cancelada. No habrá más cobros automáticos.')}
      />
      <ConfirmActionDialog
        open={confirm === 'pending'}
        onOpenChange={open => !open && setConfirm(null)}
        title="¿Descartar esta solicitud?"
        description="Se anula el pago sin terminar. Tu plan actual no cambia."
        confirmLabel="Descartar solicitud"
        cancelLabel="Volver"
        onConfirm={() => run(cancelPendingSubscription, 'Solicitud descartada.')}
      />
    </div>
  );
}

/** Pagos del negocio, con el comprobante pendiente y la solicitud de reembolso. */
export function PaymentHistory({ version, onChange }: { version: number; onChange: OnChange }) {
  const [payments, setPayments] = useState<PaymentHistoryRecord[]>([]);
  const [failed, setFailed] = useState(false);
  const [refundFor, setRefundFor] = useState<PaymentHistoryRecord | null>(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let alive = true;
    getSubscriptionPayments()
      .then(result => {
        if (!alive) return;
        setPayments(result);
        setFailed(false);
      })
      .catch(() => alive && setFailed(true));
    return () => {
      alive = false;
    };
  }, [version]);

  const sendRefund = async () => {
    if (!refundFor?.paymentId) return;
    setBusy(true);
    try {
      setPayments(await requestSubscriptionRefund(refundFor.paymentId, reason.trim()));
      setRefundFor(null);
      toast.success('Recibimos tu solicitud de reembolso. La revisaremos pronto.');
    } catch (error) {
      toastError(error, 'No se pudo enviar la solicitud.');
    } finally {
      setBusy(false);
    }
  };

  const discard = async () => {
    setBusy(true);
    try {
      onChange(await cancelPendingSubscription());
      toast.success('Pago pendiente anulado.');
    } catch (error) {
      toastError(error, 'No se pudo anular el pago.');
      onChange();
    } finally {
      setBusy(false);
    }
  };

  if (!payments.length && !failed) return null;
  return (
    <Card className="rounded-2xl p-5 sm:p-6">
      <h3 className="flex items-center gap-2 font-semibold text-foreground">
        <Receipt size={18} /> Historial de pagos
      </h3>
      {failed && (
        <p className="mt-3 text-sm text-muted-foreground">No se pudo cargar el historial. Actualiza la página.</p>
      )}
      <ul className="mt-3 divide-y divide-border/60">
        {payments.map((payment, index) => {
          const ticket = safeRedirectUrl(payment.ticketUrl);
          return (
            <li
              key={payment.paymentId ?? `manual-${index}`}
              className="flex flex-col gap-2 py-3 text-sm sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <p className="font-medium text-foreground">
                  {payment.planName} · {money(payment.amountCOP)}
                </p>
                <p className="text-xs text-muted-foreground">
                  {shortDate(payment.createdAt)} · {paymentMethodLabel(payment)}
                  {payment.periodEnd && payment.status === 'approved'
                    ? ` · cubre hasta el ${shortDate(payment.periodEnd)}`
                    : ''}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={payment.status === 'approved' ? 'default' : 'secondary'}>
                  {paymentStatusLabel(payment)}
                </Badge>
                {ticket && (
                  <Button asChild size="sm" variant="outline" className="rounded-xl">
                    <a href={ticket} target="_blank" rel="noopener noreferrer">
                      <ExternalLink size={14} className="mr-1" />
                      Terminar pago
                    </a>
                  </Button>
                )}
                {payment.status === 'pending' && !payment.automatic && (
                  <Button size="sm" variant="ghost" disabled={busy} onClick={() => void discard()}>
                    Anular
                  </Button>
                )}
                {canRefund(payment) && !payment.refundStatus && (
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-muted-foreground"
                    onClick={() => {
                      setReason('');
                      setRefundFor(payment);
                    }}
                  >
                    Pedir reembolso
                  </Button>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      <Dialog open={refundFor !== null} onOpenChange={open => !open && !busy && setRefundFor(null)}>
        <DialogContent className="rounded-3xl p-5 sm:p-6">
          <DialogHeader className="text-left">
            <DialogTitle>Pedir reembolso</DialogTitle>
            <DialogDescription>
              {refundFor && `${refundFor.planName} · ${money(refundFor.amountCOP)}. `}
              Revisaremos tu solicitud. Si se aprueba, devolvemos el dinero, se quita ese mes y se detienen los cobros
              automáticos.
            </DialogDescription>
          </DialogHeader>
          <Textarea
            value={reason}
            onChange={event => setReason(event.target.value)}
            maxLength={500}
            placeholder="Cuéntanos el motivo"
            aria-label="Motivo del reembolso"
          />
          <DialogFooter className="gap-2">
            <Button variant="outline" className="rounded-xl" disabled={busy} onClick={() => setRefundFor(null)}>
              Volver
            </Button>
            <Button
              className="rounded-xl"
              disabled={busy || reason.trim().length < 5}
              onClick={() => void sendRefund()}
            >
              Enviar solicitud
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </Card>
  );
}
