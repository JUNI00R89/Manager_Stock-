import { describe, expect, it } from 'vitest';
import {
  cheapestPlanWith,
  featureForPath,
  PLAN_CATALOG,
  preapprovalIdFromSearch,
  safeCheckoutUrl,
} from '../utils/plans';

describe('safeCheckoutUrl', () => {
  it('acepta links https de Mercado Pago', () => {
    const link =
      'https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=abc&external_reference=CHK1';
    expect(safeCheckoutUrl(link)).toBe(link);
  });

  it('descarta valores vacíos, inseguros, mal formados o de otros dominios', () => {
    for (const value of [
      undefined,
      null,
      '',
      'javascript:alert(1)',
      'http://www.mercadopago.com.co/subscriptions/checkout',
      'https://mercadopago.com.co.evil.example/checkout',
      'https://usuario:clave@www.mercadopago.com.co/checkout',
      'https://otro-sitio.example/pagar',
      'no es un link',
      'data:text/html,hola',
    ]) {
      expect(safeCheckoutUrl(value)).toBeNull();
    }
  });
});

describe('planes', () => {
  it('no hay plan gratis y solo el más barato trae prueba de 1 mes', () => {
    expect(PLAN_CATALOG.map(plan => plan.id)).toEqual(['entrepreneur', 'business', 'enterprise']);
    expect(PLAN_CATALOG.map(plan => plan.trialDays)).toEqual([30, 0, 0]);
    const cheapest = [...PLAN_CATALOG].sort((a, b) => a.priceCOP - b.priceCOP)[0];
    expect(cheapest.id).toBe('entrepreneur');
  });

  it('cada plan incluye todo lo del anterior y agrega algo que se nota', () => {
    for (let i = 1; i < PLAN_CATALOG.length; i += 1) {
      const previous = new Set(PLAN_CATALOG[i - 1].features);
      const current = new Set(PLAN_CATALOG[i].features);
      expect([...previous].every(feature => current.has(feature))).toBe(true);
      expect(current.size).toBeGreaterThan(previous.size);
    }
    expect(cheapestPlanWith('custom_roles')?.id).toBe('business');
    expect(cheapestPlanWith('audit_log')?.id).toBe('enterprise');
    expect(featureForPath('/warehouse/transfers')).toBe('transfers');
    expect(featureForPath('/products')).toBeNull();
  });

  it('solo acepta un preapproval_id bien formado al volver de Mercado Pago', () => {
    expect(preapprovalIdFromSearch('?preapproval_id=2c93808478a1')).toBe('2c93808478a1');
    expect(preapprovalIdFromSearch('?preapproval_id=../x')).toBeNull();
    expect(preapprovalIdFromSearch('?otro=1')).toBeNull();
  });
});
