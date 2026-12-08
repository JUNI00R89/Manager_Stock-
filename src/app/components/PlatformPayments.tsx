import { useCallback, useEffect, useState } from 'react';
import { toast } from 'sonner';
import {
  getBusinessPayments,
  getPaymentsToReview,
  resolveRefund,
  updatePlatformSubscription,
  type PaymentHistoryRecord,
  type PaymentReviewRecord,
  type PlatformSubscriptionRecord,
} from '../services/dataService';
import { toastError } from '../utils/notifications';
import { canRefund, paymentMethodLabel, paymentStatusLabel, shortDate } from '../utils/payments';
import { formatMoney as money } from '../utils/restaurantFormat';
import { ConfirmActionDialog } from './ConfirmActionDialog';
import { Button } from './ui/button';
import { Card } from './ui/card';

interface Target {
  businessId: string;
  businessName: string;
  payment: PaymentHistoryRecord;
}

function RefundDialog({ target, onClose, onDone }: { target: Target | null; onClose: () => void; onDone: () => void }) {
  return (
    <ConfirmActionDialog
      open={target !== null}
      onOpenChange={open => !open && onClose()}
      title={`¿Reembolsar ${money(target?.payment.amountCOP ?? 0)}?`}
      description={`Mercado Pago devuelve todo el pago a ${target?.businessName ?? ''}. Si ese mes está vigente, se quita del plan y se detienen los cobros automáticos. No se puede deshacer.`}
      confirmLabel="Reembolsar"
      destructive
      onConfirm={async () => {
        if (!target?.payment.paymentId) return;
        try {
          const { result } = await resolveRefund(target.businessId, target.payment.paymentId, 'refund');
          toast.success(result === 'refunded' ? 'Pago reembolsado.' : 'Reembolso en proceso en Mercado Pago.');
          onDone();
        } catch (error) {
          toastError(error, 'No se pudo reembolsar.');
          throw error;
        }
      }}
    />
  );
}

/** Solicitudes de reembolso y cobros con algo por resolver. No ocupa espacio si no hay ninguno. */
export function PaymentsToReview({ onChange }: { onChange: () => void }) {
  const [items, setItems] = useState<PaymentReviewRecord[]>([]);
  const [target, setTarget] = useState<Target | null>(null);
  const load = useCallback(() => {
    getPaymentsToReview()
      .then(setItems)
      .catch(error => toastError(error, 'No se pudieron cargar los pagos por revisar.'));
  }, []);
  useEffect(load, [load]);

  const decline = async (item: PaymentReviewRecord) => {
    try {
      await resolveRefund(item.businessId, item.paymentId!, 'decline');
      toast.success('Solicitud rechazada.');
      load();
    } catch (error) {
      toastError(error, 'No se pudo rechazar la solicitud.');
    }
  };

  if (!items.length) return null;
  return (
    <Card className="rounded-2xl border-amber-200 bg-amber-50/60 p-4 shadow-sm">
      <h3 className="font-semibold text-amber-950">Pagos por revisar ({items.length})</h3>
      <ul className="mt-2 divide-y divide-amber-200/70">
        {items.map(item => (
          <li
            key={item.paymentId}
            className="flex flex-col gap-2 py-3 text-sm text-amber-950 sm:flex-row sm:items-center sm:justify-between"
          >
            <div className="min-w-0">
              <p className="font-medium">
                {item.businessName} · {money(item.amountCOP)} · {shortDate(item.createdAt)}
              </p>
              <p className="break-words text-xs">
                {item.reviewNote ?? `Pide reembolso: «${item.refundReason ?? 'sin motivo'}»`}
              </p>
            </div>
            <div className="flex shrink-0 gap-2">
              {canRefund(item) && (
                <Button size="sm" onClick={() => setTarget({ ...item, payment: item })}>
                  Reembolsar
                </Button>
              )}
              {item.refundStatus === 'requested' && (
                <Button size="sm" variant="ghost" onClick={() => void decline(item)}>
                  Rechazar
                </Button>
              )}
            </div>
          </li>
        ))}
      </ul>
      <RefundDialog
        target={target}
        onClose={() => setTarget(null)}
        onDone={() => {
          load();
          onChange();
        }}
      />
    </Card>
  );
}

/** Historial de un negocio en su tarjeta, con reembolso y cancelación de los cobros automáticos. */
export function BusinessPayments({
  subscription,
  onChange,
}: {
  subscription: PlatformSubscriptionRecord;
  onChange: () => void;
}) {
  const { businessId, businessName } = subscription;
  const [payments, setPayments] = useState<PaymentHistoryRecord[] | null>(null);
  const [target, setTarget] = useState<Target | null>(null);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const load = () =>
    getBusinessPayments(businessId)
      .then(setPayments)
      .catch(error => toastError(error, 'No se pudieron cargar los pagos.'));

  return (
    <div className="mt-3 text-sm">
      <div className="flex flex-wrap gap-2">
        <Button size="sm" variant="ghost" onClick={() => (payments ? setPayments(null) : void load())}>
          {payments ? 'Ocultar pagos' : 'Ver pagos'}
        </Button>
        {subscription.mercadoPagoLinked && (
          <Button size="sm" variant="ghost" onClick={() => setConfirmCancel(true)}>
            Cancelar cobros automáticos
          </Button>
        )}
      </div>
      {payments && (
        <ul className="mt-2 divide-y divide-slate-100">
          {!payments.length && <li className="py-2 text-xs text-slate-500">Sin pagos registrados.</li>}
          {payments.map((payment, index) => (
            <li key={payment.paymentId ?? `manual-${index}`} className="flex items-center justify-between gap-2 py-2">
              <span className="text-xs text-slate-600">
                {shortDate(payment.createdAt)} · {money(payment.amountCOP)} · {paymentMethodLabel(payment)} ·{' '}
                {paymentStatusLabel(payment)}
              </span>
              {canRefund(payment) && (
                <Button size="sm" variant="ghost" onClick={() => setTarget({ businessId, businessName, payment })}>
                  Reembolsar
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      <RefundDialog
        target={target}
        onClose={() => setTarget(null)}
        onDone={() => {
          void load();
          onChange();
        }}
      />
      <ConfirmActionDialog
        open={confirmCancel}
        onOpenChange={setConfirmCancel}
        title="¿Cancelar los cobros automáticos?"
        description={`Mercado Pago no le cobrará más a ${businessName}. Conserva su plan hasta la fecha ya pagada.`}
        confirmLabel="Cancelar cobros"
        cancelLabel="Volver"
        destructive
        onConfirm={async () => {
          try {
            await updatePlatformSubscription(businessId, 'cancel_renewal');
            toast.success('Cobros automáticos cancelados.');
            onChange();
          } catch (error) {
            toastError(error, 'No se pudieron cancelar los cobros.');
            throw error;
          }
        }}
      />
    </div>
  );
}
