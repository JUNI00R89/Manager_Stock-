import { useState, type FormEvent } from 'react';
import type { OneTimePaymentForm } from '../services/dataService';
import { Button } from './ui/button';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog';
import { Input } from './ui/input';

const FIELDS = [
  { id: 'first_name', label: 'Nombre', autoComplete: 'given-name' },
  { id: 'last_name', label: 'Apellido', autoComplete: 'family-name' },
  { id: 'phone', label: 'Celular', autoComplete: 'tel-national', inputMode: 'numeric', pattern: '[0-9]{7,10}' },
  { id: 'street', label: 'Dirección', autoComplete: 'street-address' },
  { id: 'city', label: 'Ciudad', autoComplete: 'address-level2' },
] as const;

type PsePayer = Pick<OneTimePaymentForm['payer'], 'first_name' | 'last_name' | 'phone' | 'address'>;

/** PSE exige estos datos y el formulario de Mercado Pago no los pide. No se guardan en Manager Stock. */
export function PsePayerDialog({
  open,
  onCancel,
  onSubmit,
}: {
  open: boolean;
  onCancel: () => void;
  onSubmit: (payer: PsePayer) => void;
}) {
  const [values, setValues] = useState<Record<string, string>>({});
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const value = (id: string) => (values[id] ?? '').trim();
    onSubmit({
      first_name: value('first_name'),
      last_name: value('last_name'),
      phone: { area_code: '57', number: value('phone') },
      address: { street_name: value('street'), city: value('city') },
    });
  };
  return (
    <Dialog open={open} onOpenChange={next => !next && onCancel()}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto rounded-3xl p-5 sm:p-6">
        <DialogHeader className="text-left">
          <DialogTitle>Datos para PSE</DialogTitle>
          <DialogDescription>PSE los pide para autorizar el pago. Manager Stock no los guarda.</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-3">
          {FIELDS.map(({ id, label, ...input }) => (
            <label key={id} className="block space-y-1 text-sm font-medium">
              <span>{label}</span>
              <Input
                {...input}
                required
                minLength={2}
                maxLength={80}
                value={values[id] ?? ''}
                onChange={event => setValues(current => ({ ...current, [id]: event.target.value }))}
              />
            </label>
          ))}
          <Button type="submit" className="w-full rounded-xl">
            Continuar al banco
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
