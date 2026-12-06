import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { BusinessSubscriptionRecord, PaymentHistoryRecord } from '../services/dataService';

const mocks = vi.hoisted(() => ({ cancel: vi.fn(), discard: vi.fn(), payments: vi.fn(), refund: vi.fn() }));
vi.mock('../services/dataService', () => ({
  cancelSubscription: mocks.cancel,
  cancelPendingSubscription: mocks.discard,
  getSubscriptionPayments: mocks.payments,
  requestSubscriptionRefund: mocks.refund,
}));

import { PaymentHistory, SubscriptionActions } from './SubscriptionManager';

const active = {
  plan: { id: 'business', name: 'Negocio', priceCOP: 79900 },
  status: 'active',
  inForce: true,
  pendingPlan: null,
  mercadoPagoLinked: true,
  expiresAt: '2027-01-15T15:00:00+00:00',
} as unknown as BusinessSubscriptionRecord;
const payment: PaymentHistoryRecord = {
  paymentId: '10',
  planId: 'business',
  planName: 'Negocio',
  amountCOP: 79900,
  refundedCOP: 0,
  method: 'pse',
  status: 'approved',
  automatic: false,
  ticketUrl: null,
  refundRequestedAt: null,
  refundReason: null,
  refundStatus: null,
  createdAt: '2026-12-15T15:00:00+00:00',
  periodStart: null,
  periodEnd: null,
};
const actions = (subscription: BusinessSubscriptionRecord, onChange = vi.fn()) =>
  render(
    <MemoryRouter>
      <SubscriptionActions subscription={subscription} checkoutEnabled onChange={onChange} />
    </MemoryRouter>,
  );

describe('administrar la suscripción', () => {
  beforeEach(() => Object.values(mocks).forEach(mock => mock.mockReset()));

  it('cancela la renovación solo después de confirmar', async () => {
    const onChange = vi.fn();
    const cancelled = { ...active, mercadoPagoLinked: false };
    mocks.cancel.mockResolvedValue(cancelled);
    const user = userEvent.setup();
    actions(active, onChange);
    await user.click(screen.getByRole('button', { name: 'Cancelar renovación' }));
    expect(mocks.cancel).not.toHaveBeenCalled();
    expect(screen.getByText(/hasta el 15/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Cancelar renovación' }));
    expect(onChange).toHaveBeenCalledWith(cancelled);
  });

  it('si canceló ofrece reactivar y no volver a cancelar', () => {
    actions({ ...active, mercadoPagoLinked: false, cancelledAt: '2026-12-20T00:00:00+00:00' });
    expect(screen.getByRole('link', { name: 'Activar renovación automática' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Cancelar renovación' })).not.toBeInTheDocument();
  });

  it('pide el reembolso con un motivo', async () => {
    mocks.payments.mockResolvedValue([payment]);
    mocks.refund.mockResolvedValue([{ ...payment, refundStatus: 'requested' }]);
    const user = userEvent.setup();
    render(<PaymentHistory version={0} onChange={vi.fn()} />);
    await user.click(await screen.findByRole('button', { name: 'Pedir reembolso' }));
    expect(screen.getByRole('button', { name: 'Enviar solicitud' })).toBeDisabled();
    await user.type(screen.getByLabelText('Motivo del reembolso'), 'Pagué dos veces');
    await user.click(screen.getByRole('button', { name: 'Enviar solicitud' }));
    expect(mocks.refund).toHaveBeenCalledWith('10', 'Pagué dos veces');
    expect(await screen.findByText('Reembolso solicitado')).toBeInTheDocument();
  });

  it('un comprobante pendiente se puede terminar o anular', async () => {
    mocks.payments.mockResolvedValue([
      { ...payment, status: 'pending', ticketUrl: 'https://www.mercadopago.com.co/t' },
    ]);
    mocks.discard.mockResolvedValue(active);
    const user = userEvent.setup();
    render(<PaymentHistory version={0} onChange={vi.fn()} />);
    expect(await screen.findByRole('link', { name: 'Terminar pago' })).toHaveAttribute('rel', 'noopener noreferrer');
    await user.click(screen.getByRole('button', { name: 'Anular' }));
    expect(mocks.discard).toHaveBeenCalled();
  });
});
