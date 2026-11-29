import type { PlanFeature, SubscriptionPlanRecord } from '../services/dataService';

/**
 * Espejo de backend/core/config.py (planes) y backend/core/plans.py (rutas por función).
 * La API es la que valida; aquí solo se usa para mostrar, bloquear y explicar.
 */
const CORE: PlanFeature[] = ['pos', 'inventory', 'catalog', 'customers', 'suppliers', 'cash', 'reports_basic'];
const BUSINESS: PlanFeature[] = [...CORE, 'custom_roles', 'product_import', 'purchasing'];
const ENTERPRISE: PlanFeature[] = [...BUSINESS, 'transfers', 'inventory_counts', 'audit_log', 'priority_support'];

export const NO_PLAN: SubscriptionPlanRecord = {
  id: 'none',
  name: 'Sin plan',
  priceCOP: 0,
  maxUsers: 1,
  maxProducts: 0,
  trialDays: 0,
  features: [],
  selectable: false,
};

export const PLAN_CATALOG: SubscriptionPlanRecord[] = [
  {
    id: 'entrepreneur',
    name: 'Emprendedor',
    priceCOP: 39900,
    maxUsers: 3,
    maxProducts: 1000,
    trialDays: 30,
    features: CORE,
    selectable: true,
  },
  {
    id: 'business',
    name: 'Negocio',
    priceCOP: 79900,
    maxUsers: 10,
    maxProducts: 5000,
    trialDays: 0,
    features: BUSINESS,
    selectable: true,
  },
  {
    id: 'enterprise',
    name: 'Empresarial',
    priceCOP: 149900,
    maxUsers: 25,
    maxProducts: 20000,
    trialDays: 0,
    features: ENTERPRISE,
    selectable: true,
  },
];

export const FEATURE_LABELS: Record<PlanFeature, string> = {
  pos: 'Punto de venta y ventas',
  inventory: 'Inventario: entradas, salidas, mermas, ajustes y lotes',
  catalog: 'Catálogo de productos y categorías',
  customers: 'Clientes',
  suppliers: 'Proveedores',
  cash: 'Caja: apertura, cierre y arqueo',
  reports_basic: 'Dashboard y reportes',
  custom_roles: 'Roles personalizados',
  product_import: 'Importación masiva de productos (Excel)',
  purchasing: 'Compras: órdenes, historial de precios y reabastecimiento',
  transfers: 'Traslados entre bodegas',
  inventory_counts: 'Conteos físicos con revisión',
  audit_log: 'Registro de actividad',
  priority_support: 'Soporte prioritario',
};

/** Pantallas que dependen de una función de plan. */
export const ROUTE_FEATURES: Record<string, PlanFeature> = {
  '/activity': 'audit_log',
  '/warehouse/purchase-orders': 'purchasing',
  '/warehouse/transfers': 'transfers',
  '/warehouse/counts': 'inventory_counts',
};

export function planById(id: string | null | undefined): SubscriptionPlanRecord {
  return PLAN_CATALOG.find(plan => plan.id === id) ?? NO_PLAN;
}

export function cheapestPlanWith(feature: PlanFeature): SubscriptionPlanRecord | null {
  return PLAN_CATALOG.find(plan => plan.features?.includes(feature)) ?? null;
}

export function featureForPath(path: string): PlanFeature | null {
  return ROUTE_FEATURES[path] ?? null;
}

/** Hosts desde los que se acepta abrir un pago. */
const MERCADOPAGO_HOSTS = new Set([
  'www.mercadopago.com.co',
  'mercadopago.com.co',
  'www.mercadopago.com',
  'mercadopago.com',
]);

/** Solo se abren links https:// de Mercado Pago; cualquier otro valor se descarta. */
export function safeCheckoutUrl(value?: string | null): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password || url.port) return null;
    return MERCADOPAGO_HOSTS.has(url.hostname.toLowerCase()) ? url.toString() : null;
  } catch {
    return null;
  }
}

/** Id de suscripción que Mercado Pago agrega al volver (?preapproval_id=...); null si no es válido. */
export function preapprovalIdFromSearch(search: string): string | null {
  const value = new URLSearchParams(search).get('preapproval_id');
  return value && /^[A-Za-z0-9_-]{1,64}$/.test(value) ? value : null;
}
