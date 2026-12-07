import { useCallback, useEffect, useState } from 'react';
import { toast } from 'sonner';
import { api } from '../services/dataService';
import { toastError } from '../utils/notifications';
import { rangeText } from './CustomTemplateRequest';
import { Button } from './ui/button';
import { Card } from './ui/card';

type TemplateRequest = { id: string; minimum: number; maximum: number; body: string; createdAt: string };

/** Plantillas a medida por atender. No ocupa espacio si no hay ninguna. */
export function PlatformTemplateRequests() {
  const [items, setItems] = useState<TemplateRequest[]>([]);
  const [busy, setBusy] = useState(false);
  const load = useCallback(
    () =>
      api<TemplateRequest[]>('/platform/template-requests')
        .then(setItems)
        .catch(error => toastError(error, 'No se pudieron cargar las solicitudes de plantillas.')),
    [],
  );
  useEffect(() => void load(), [load]);

  const attend = async (id: string) => {
    setBusy(true);
    try {
      await api(`/platform/template-requests/${id}/attended`, { method: 'POST' });
      toast.success('Solicitud atendida.');
    } catch (error) {
      toastError(error, 'No se pudo marcar la solicitud.');
    }
    await load();
    setBusy(false);
  };

  if (!items.length) return null;
  return (
    <Card className="rounded-2xl border-amber-200 bg-amber-50/60 p-4 text-amber-950 shadow-sm">
      <h3 className="font-semibold">Plantillas a medida por atender ({items.length})</h3>
      <ul className="mt-2 divide-y divide-amber-200/70">
        {items.map(item => (
          <li key={item.id} className="flex flex-col gap-3 py-3 text-sm sm:flex-row sm:items-start sm:justify-between">
            <div className="min-w-0">
              <p className="font-medium">
                {new Date(item.createdAt).toLocaleDateString('es-CO', { dateStyle: 'medium' })} · {rangeText(item)}
              </p>
              <p className="mt-1 whitespace-pre-wrap break-words text-xs leading-5">{item.body}</p>
            </div>
            <Button size="sm" className="shrink-0" disabled={busy} onClick={() => void attend(item.id)}>
              Marcar atendida
            </Button>
          </li>
        ))}
      </ul>
    </Card>
  );
}
