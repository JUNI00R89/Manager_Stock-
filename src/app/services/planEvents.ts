/** Aviso sin dependencias: algo cambió en el plan (pago confirmado, respuesta 402, etc.). */
type Listener = () => void;
const listeners = new Set<Listener>();

export function onPlanChanged(listener: Listener): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function notifyPlanChanged(): void {
  listeners.forEach(listener => {
    try {
      listener();
    } catch {
      /* un oyente con error no impide avisar a los demás */
    }
  });
}
