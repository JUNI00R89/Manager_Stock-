import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { PsePayerDialog } from './PsePayerDialog';

it('pide los datos que PSE exige y no deja continuar sin ellos', async () => {
  const onSubmit = vi.fn();
  const user = userEvent.setup();
  render(<PsePayerDialog open onCancel={vi.fn()} onSubmit={onSubmit} />);
  await user.click(screen.getByRole('button', { name: 'Continuar al banco' }));
  expect(onSubmit).not.toHaveBeenCalled();
  for (const [label, value] of [
    ['Nombre', 'Ana'],
    ['Apellido', 'Pérez'],
    ['Celular', '3001234567'],
    ['Dirección', 'Cra 45 # 12-30'],
    ['Ciudad', 'Medellín'],
  ])
    await user.type(screen.getByLabelText(label), value);
  await user.click(screen.getByRole('button', { name: 'Continuar al banco' }));
  expect(onSubmit).toHaveBeenCalledWith({
    first_name: 'Ana',
    last_name: 'Pérez',
    phone: { area_code: '57', number: '3001234567' },
    address: { street_name: 'Cra 45 # 12-30', city: 'Medellín' },
  });
});
