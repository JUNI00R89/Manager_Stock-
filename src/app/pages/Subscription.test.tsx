import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { BusinessSubscriptionRecord, SubscriptionPlanRecord } from '../services/dataService';

// En el oficial no hay plan Gratis: sin plan el negocio queda en solo lectura (plan «none»).
const plans: SubscriptionPlanRecord[] = [
  { id: 'none', name: 'Sin plan', priceCOP: 0, maxUsers: 1, maxProducts: 0, selectable: false },
  { id: 'entrepreneur', name: 'Emprendedor', priceCOP: 39900, maxUsers: 3, maxProducts: 1000, trialDays: 30 },
  { id: 'business', name: 'Negocio', priceCOP: 79900, maxUsers: 10, maxProducts: 5000 },
];
const noPlan = { plan: plans[0], status: 'active', pendingPlan: null } as unknown as BusinessSubscriptionRecord;
const pending = {
  plan: plans[0],
  status: 'pending_payment',
  pendingPlan: plans[2],
  checkoutUrl: null,
} as unknown as BusinessSubscriptionRecord;
const selectMock = vi.fn();
const currentMock = vi.fn();
const checkoutMock = vi.fn();

vi.mock('../components/Layout', () => ({ Layout: ({ children }: { children: React.ReactNode }) => <>{children}</> }));
vi.mock('../components/PlanGate', () => ({ refreshPlanFeatures: () => undefined }));
vi.mock('../services/dataService', () => ({
  getSubscriptionPlans: () => Promise.resolve(plans),
  getBusinessSubscription: () => currentMock(),
  selectSubscriptionPlan: (id: string) => selectMock(id),
  getCheckoutConfig: () => checkoutMock(),
  confirmMercadoPagoReturn: vi.fn(),
  getSubscriptionPayments: () => Promise.resolve([]),
}));

import { Subscription } from './Subscription';

const renderPage = (url: string) =>
  render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path="/subscription" element={<Subscription />} />
        <Route path="/subscription/checkout" element={<p>Pasarela de pago</p>} />
      </Routes>
    </MemoryRouter>,
  );

describe('Suscripción con el plan elegido al registrarse', () => {
  beforeEach(() => {
    selectMock.mockReset();
    currentMock.mockReset();
    checkoutMock.mockReset();
    checkoutMock.mockResolvedValue({ enabled: false, publicKey: null, trialAvailable: true, plans: [] });
  });

  it('muestra el plan elegido y al activarlo queda solicitado', async () => {
    currentMock.mockResolvedValue(noPlan);
    selectMock.mockResolvedValue(pending);
    sessionStorage.setItem('manager_stock_plan_elegido', 'business');
    const user = userEvent.setup();
    renderPage('/subscription?plan=business');

    expect(await screen.findByText('Plan que elegiste')).toBeInTheDocument();
    expect(sessionStorage.getItem('manager_stock_plan_elegido')).toBeNull();
    await user.click(screen.getByRole('button', { name: 'Activar Negocio' }));

    expect(selectMock).toHaveBeenCalledWith('business');
    expect(await screen.findByText(/Solicitud pendiente/)).toBeInTheDocument();
    expect(screen.queryByText('Plan que elegiste')).not.toBeInTheDocument();
  });

  it('con la pasarela propia, activar lleva al pago dentro de Manager Stock', async () => {
    currentMock.mockResolvedValue(noPlan);
    checkoutMock.mockResolvedValue({ enabled: true, publicKey: 'TEST-x', trialAvailable: true, plans: [] });
    const user = userEvent.setup();
    renderPage('/subscription?plan=entrepreneur');

    expect(await screen.findByText(/Incluye 1 mes gratis/)).toBeInTheDocument();
    await vi.waitFor(() => expect(checkoutMock).toHaveBeenCalled());
    await user.click(screen.getByRole('button', { name: 'Activar Emprendedor' }));

    expect(await screen.findByText('Pasarela de pago')).toBeInTheDocument();
    expect(selectMock).not.toHaveBeenCalled();
  });

  it('no insiste si ese plan ya está solicitado', async () => {
    currentMock.mockResolvedValue(pending);
    renderPage('/subscription?plan=business');

    expect(await screen.findByText(/Solicitud pendiente/)).toBeInTheDocument();
    expect(screen.queryByText('Plan que elegiste')).not.toBeInTheDocument();
  });

  it('se puede dejar para después', async () => {
    currentMock.mockResolvedValue(noPlan);
    const user = userEvent.setup();
    renderPage('/subscription?plan=business');

    await user.click(await screen.findByRole('button', { name: 'Ahora no' }));
    expect(screen.queryByText('Plan que elegiste')).not.toBeInTheDocument();
    expect(selectMock).not.toHaveBeenCalled();
  });
});
