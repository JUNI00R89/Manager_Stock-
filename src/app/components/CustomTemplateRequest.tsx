import { useRef, useState, type FormEvent } from 'react';
import { ChevronRight, PencilRuler } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/dataService';
import { Button } from './ui/button';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import { Input } from './ui/input';
import { Textarea } from './ui/textarea';

type Range = { minimum: number; maximum: number };
type Receipt = Range & { id: string };
type Rates = { base: Range; options: Record<string, Range & { label: string }>; pending: Receipt | null };
const money = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 0 });
export const rangeText = (range: Range) => `$${money.format(range.minimum)} – $${money.format(range.maximum)} COP`;

export function CustomTemplateRequest() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [rates, setRates] = useState<Rates | null>(null);
  const [company, setCompany] = useState('');
  const [idea, setIdea] = useState('');
  const [phone, setPhone] = useState('');
  const [options, setOptions] = useState<string[]>([]);
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const attempt = useRef({ body: '', key: '' });
  if (user?.role !== 'owner') return null;

  async function loadRates() {
    setError('');
    try {
      const loaded = await api<Rates>('/template-requests');
      setRates(loaded);
      setReceipt(loaded.pending);
    } catch {
      setError('No pudimos cargar las tarifas. Comprueba tu conexión.');
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!rates || busy) return;
    setBusy(true);
    setError('');
    try {
      const data = { company: company.trim(), idea: idea.trim(), phone: phone.trim(), options: [...options].sort() };
      const body = JSON.stringify(data);
      if (attempt.current.body !== body) {
        attempt.current = {
          body,
          key: Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join(
            '',
          ),
        };
      }
      setReceipt(
        await api<Receipt>('/template-requests', {
          method: 'POST',
          body: JSON.stringify({ ...data, key: attempt.current.key }),
        }),
      );
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'No pudimos registrar tu solicitud. Intenta nuevamente.');
    } finally {
      setBusy(false);
    }
  }

  const estimate =
    rates &&
    options.reduce(
      (total, key) => ({
        minimum: total.minimum + rates.options[key].minimum,
        maximum: total.maximum + rates.options[key].maximum,
      }),
      rates.base,
    );

  return (
    <Dialog
      open={open}
      onOpenChange={value => {
        if (busy) return;
        setOpen(value);
        if (value) void loadRates();
      }}
    >
      <DialogTrigger asChild>
        <button
          type="button"
          className="w-full flex items-center gap-4 p-4 rounded-2xl border border-border bg-card hover:border-orange-400 hover:shadow-sm text-left transition-all"
        >
          <span className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-orange-50 text-orange-600 dark:bg-orange-950/40 dark:text-orange-400">
            <PencilRuler size={22} />
          </span>
          <span className="flex-1">
            <span className="block text-sm font-semibold">
              {receipt ? 'Ver mi solicitud de plantilla' : 'Solicitar una plantilla a medida'}
            </span>
            <span className="block text-xs text-muted-foreground">
              Cuéntanos tu idea y calcula el costo aproximado.
            </span>
          </span>
          <ChevronRight size={18} className="text-muted-foreground" />
        </button>
      </DialogTrigger>
      <DialogContent className="max-h-[90dvh] overflow-y-auto rounded-2xl">
        <DialogHeader>
          <DialogTitle>{receipt ? 'Solicitud registrada' : 'Plantilla a medida'}</DialogTitle>
          <DialogDescription>
            {receipt
              ? 'El equipo de Manager Stock revisará tu idea y te contactará.'
              : 'Describe cómo trabaja tu empresa para estimar el desarrollo.'}
          </DialogDescription>
        </DialogHeader>
        {receipt ? (
          <div className="space-y-3">
            <p className="text-sm break-all">Referencia: {receipt.id}</p>
            <p>{rangeText(receipt)}</p>
            <Button onClick={() => setOpen(false)}>Volver a las plantillas</Button>
          </div>
        ) : (
          <form className="space-y-4" onSubmit={submit}>
            <fieldset disabled={busy} className="space-y-4">
              <p className="text-sm text-muted-foreground">
                Contacto: {user.name} · {user.email}
              </p>
              <label className="grid gap-1 text-sm font-medium">
                Nombre de la empresa
                <Input
                  required
                  minLength={2}
                  maxLength={120}
                  value={company}
                  onChange={e => setCompany(e.target.value)}
                />
              </label>
              <label className="grid gap-1 text-sm font-medium">
                Teléfono de contacto (opcional)
                <Input type="tel" maxLength={30} value={phone} onChange={e => setPhone(e.target.value)} />
              </label>
              <label className="grid gap-1 text-sm font-medium">
                ¿Cómo trabajas hoy y qué quieres que haga la plantilla?
                <Textarea
                  required
                  minLength={20}
                  maxLength={3000}
                  placeholder="Por ejemplo, recibimos pedidos por WhatsApp y necesitamos reservar el inventario hasta confirmar el pago."
                  value={idea}
                  onChange={e => setIdea(e.target.value)}
                />
              </label>
              {rates && (
                <fieldset className="space-y-2">
                  <legend className="mb-2 text-sm font-semibold">Funciones adicionales</legend>
                  {Object.entries(rates.options).map(([key, option]) => (
                    <label key={key} className="flex items-center gap-3 rounded-xl border border-border p-3 text-sm">
                      <input
                        type="checkbox"
                        checked={options.includes(key)}
                        onChange={e =>
                          setOptions(e.target.checked ? [...options, key] : options.filter(item => item !== key))
                        }
                      />
                      <span>
                        {option.label}
                        <small className="block text-muted-foreground">+ {rangeText(option)}</small>
                      </span>
                    </label>
                  ))}
                </fieldset>
              )}
            </fieldset>
            {estimate && (
              <div className="rounded-xl bg-muted p-4 text-sm" aria-live="polite">
                <p>Desarrollo estimado</p>
                <strong>{rangeText(estimate)}</strong>
                <p className="mt-1 text-xs text-muted-foreground">
                  El valor final se acuerda al revisar tu idea. Enviar esta solicitud es gratis.
                </p>
              </div>
            )}
            {error && (
              <p role="alert" className="text-sm text-destructive">
                {error}
              </p>
            )}
            {!rates &&
              (error ? (
                <Button type="button" variant="outline" onClick={loadRates}>
                  Reintentar carga
                </Button>
              ) : (
                <p role="status">Cargando tarifas…</p>
              ))}
            <Button
              className="w-full bg-orange-500 text-white hover:bg-orange-600"
              disabled={!rates || busy || company.trim().length < 2 || idea.trim().length < 20}
            >
              {busy ? 'Registrando…' : 'Enviar solicitud'}
            </Button>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
}
