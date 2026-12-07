import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { api } from '../services/dataService';
import { PlatformTemplateRequests } from './PlatformTemplateRequests';

vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ user: null }) }));
vi.mock('../services/dataService', () => ({ api: vi.fn() }));

it('lista las solicitudes y las retira al atenderlas', async () => {
  vi.mocked(api)
    .mockResolvedValueOnce([
      { id: 's1', minimum: 1, maximum: 2, body: 'Empresa: Bodega Sur', createdAt: '2026-12-06T12:00:00+00:00' },
    ])
    .mockResolvedValueOnce({ id: 's1' })
    .mockResolvedValueOnce([]);
  render(<PlatformTemplateRequests />);
  expect(await screen.findByText('Empresa: Bodega Sur')).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Marcar atendida' }));
  await waitFor(() => expect(screen.queryByText('Empresa: Bodega Sur')).not.toBeInTheDocument());
  expect(api).toHaveBeenCalledWith('/platform/template-requests/s1/attended', { method: 'POST' });
});
