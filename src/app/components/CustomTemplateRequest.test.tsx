import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { api } from '../services/dataService';
import { CustomTemplateRequest } from './CustomTemplateRequest';

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ user: { role: 'owner', name: 'Ana', email: 'ana@example.test' } }),
}));
vi.mock('../services/dataService', () => ({ api: vi.fn() }));

describe('solicitud de plantilla', () => {
  it('actualiza el estimado, conserva los datos al reintentar y muestra la referencia', async () => {
    vi.mocked(api)
      .mockResolvedValueOnce({
        base: { minimum: 350000, maximum: 550000 },
        options: { reports: { label: 'Reportes', minimum: 120000, maximum: 250000 } },
        pending: null,
      })
      .mockRejectedValueOnce(new Error('Sin conexión'))
      .mockResolvedValueOnce({ id: 'solicitud-123', minimum: 470000, maximum: 800000 });
    render(<CustomTemplateRequest />);
    fireEvent.click(screen.getByRole('button', { name: /Solicitar una plantilla/ }));
    expect(await screen.findByText('$350.000 – $550.000 COP')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('checkbox', { name: /Reportes/ }));
    expect(screen.getByText('$470.000 – $800.000 COP')).toBeInTheDocument();
    const send = screen.getByRole('button', { name: 'Enviar solicitud' });
    expect(send).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Nombre de la empresa'), { target: { value: 'Empresa Sur' } });
    fireEvent.change(screen.getByLabelText(/Cómo trabajas/), {
      target: { value: 'Necesitamos reportes para varias sedes.' },
    });
    fireEvent.click(send);
    expect(await screen.findByRole('alert')).toHaveTextContent('Sin conexión');
    fireEvent.click(send);
    expect(await screen.findByText(/solicitud-123/)).toBeInTheDocument();
    expect(vi.mocked(api).mock.calls[1]).toEqual(vi.mocked(api).mock.calls[2]);
  });

  it('muestra la solicitud pendiente al volver a entrar', async () => {
    const pending = { id: 'solicitud-9', minimum: 350000, maximum: 550000 };
    vi.mocked(api).mockResolvedValueOnce({ base: pending, options: {}, pending });
    render(<CustomTemplateRequest />);
    fireEvent.click(screen.getByRole('button', { name: /Solicitar una plantilla/ }));
    expect(await screen.findByText(/solicitud-9/)).toBeInTheDocument();
  });
});
