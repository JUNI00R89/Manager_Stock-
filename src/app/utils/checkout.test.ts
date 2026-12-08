import { describe, expect, it } from 'vitest';
import { safeRedirectUrl, toOneTimePayment } from './checkout';

describe('toOneTimePayment', () => {
  it('toma los datos de PSE del Payment Brick y nunca envía el monto', () => {
    const form = toOneTimePayment({
      payment_method_id: 'pse',
      transaction_amount: 1600,
      transaction_details: { financial_institution: '1507' },
      payer: {
        email: 'ana@correo.co',
        entity_type: 'individual',
        first_name: 'Ana',
        identification: { type: 'CC', number: '1020304050' },
        address: { zip_code: '110111', city: 'Bogotá', extra: 'x' },
        phone: { area_code: '57', number: 3001234567 },
        hacker: true,
      },
      callback_url: 'https://evil.example',
    });
    expect(form).not.toBeNull();
    expect(JSON.stringify(form)).not.toContain('1600');
    expect(JSON.stringify(form)).not.toContain('evil');
    expect(form?.financial_institution).toBe('1507');
    expect(form?.payment_type).toBe('bank_transfer');
    expect(form?.payer.address).toEqual({ zip_code: '110111', city: 'Bogotá' });
    expect(form?.payer.phone).toEqual({ area_code: '57', number: '3001234567' });
    expect(form?.payer).not.toHaveProperty('hacker');
  });

  it('toma el token y el tipo de tarjeta', () => {
    const form = toOneTimePayment(
      {
        payment_method_id: 'debvisa',
        token: 'abc12345',
        issuer_id: 205,
        installments: 1,
        payer: { email: 'a@b.co', identification: { type: 'CC', number: '123' } },
      },
      'debit_card',
    );
    expect(form).toMatchObject({ token: 'abc12345', payment_type: 'debit_card' });
  });

  it('rechaza formularios incompletos', () => {
    expect(toOneTimePayment(null)).toBeNull();
    expect(toOneTimePayment({ payment_method_id: 'pse' })).toBeNull();
    expect(toOneTimePayment({ payer: { email: 'a@b.co' } })).toBeNull();
  });
});

describe('safeRedirectUrl', () => {
  it('solo acepta https', () => {
    expect(safeRedirectUrl('https://www.pse.com.co/x')).toBe('https://www.pse.com.co/x');
    for (const bad of ['http://banco.co', 'javascript:alert(1)', 'https://u:p@banco.co', '', null]) {
      expect(safeRedirectUrl(bad)).toBeNull();
    }
  });
});
