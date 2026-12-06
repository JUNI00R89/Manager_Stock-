import type { PaymentHistoryRecord } from '../services/dataService';

const METHODS: Record<string, string> = {
  pse: 'PSE',
  efecty: 'Efecty',
  visa: 'Visa',
  master: 'Mastercard',
  amex: 'American Express',
  debvisa: 'Visa débito',
  debmaster: 'Mastercard débito',
  account_money: 'Saldo de Mercado Pago',
  manual: 'Registrado por el equipo',
};

const STATUS: Record<string, string> = {
  approved: 'Aprobado',
  pending: 'Pendiente',
  in_process: 'En revisión',
  authorized: 'En proceso',
  rejected: 'Rechazado',
  cancelled: 'Anulado',
  refunded: 'Reembolsado',
  charged_back: 'Desconocido ante el banco',
  in_mediation: 'En disputa',
};

export const paymentMethodLabel = (payment: PaymentHistoryRecord) =>
  METHODS[payment.method ?? ''] ?? payment.method ?? (payment.automatic ? 'Cobro automático' : 'Mercado Pago');

export function paymentStatusLabel(payment: PaymentHistoryRecord) {
  if (payment.status === 'approved') {
    if (payment.refundStatus === 'requested') return 'Reembolso solicitado';
    if (payment.refundStatus === 'processing') return 'Reembolso en proceso';
    if (payment.refundedCOP > 0) return 'Reembolso parcial';
  }
  return STATUS[payment.status] ?? 'En proceso';
}

export const canRefund = (payment: PaymentHistoryRecord) =>
  Boolean(payment.paymentId) && payment.status === 'approved' && payment.refundStatus !== 'processing';

export const shortDate = (value: string | null) =>
  value ? new Date(value).toLocaleDateString('es-CO', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';
