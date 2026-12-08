import type { OneTimePaymentForm, PaymentType } from '../services/dataService';

type Dict = Record<string, unknown>;
const isDict = (value: unknown): value is Dict => typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown) => (typeof value === 'string' && value.trim() ? value.trim() : undefined);

/**
 * Convierte lo que entrega el Payment Brick en lo que acepta el backend. Se envían solo
 * campos conocidos y NUNCA el monto: el backend lo calcula con el precio del plan.
 */
export function toOneTimePayment(formData: unknown, selected?: string): OneTimePaymentForm | null {
  if (!isDict(formData)) return null;
  const methodId = text(formData.payment_method_id);
  const payer = isDict(formData.payer) ? formData.payer : {};
  const email = text(payer.email);
  if (!methodId || !email) return null;
  const identification = isDict(payer.identification) ? payer.identification : null;
  const address = isDict(payer.address) ? payer.address : null;
  const phone = isDict(payer.phone) ? payer.phone : null;
  const details = isDict(formData.transaction_details) ? formData.transaction_details : {};
  const cardType: PaymentType = methodId.startsWith('deb')
    ? 'debit_card'
    : selected === 'prepaid_card'
      ? 'prepaid_card'
      : 'credit_card';
  const paymentType: PaymentType = methodId === 'pse' ? 'bank_transfer' : methodId === 'efecty' ? 'ticket' : cardType;
  const form: OneTimePaymentForm = {
    payment_method_id: methodId,
    payment_type: paymentType,
    payer: {
      email,
      entity_type:
        payer.entity_type === 'individual' || payer.entity_type === 'association' ? payer.entity_type : undefined,
      first_name: text(payer.first_name),
      last_name: text(payer.last_name),
      identification:
        identification && text(identification.type) && text(identification.number)
          ? { type: text(identification.type)!, number: text(identification.number)! }
          : undefined,
      address: address
        ? Object.fromEntries(
            ['zip_code', 'street_name', 'street_number', 'neighborhood', 'city', 'federal_unit']
              .map(key => [key, text(address[key])])
              .filter(([, value]) => value),
          )
        : undefined,
      // Mercado Pago lo exige para PSE.
      phone: phone
        ? { area_code: text(String(phone.area_code ?? '')), number: text(String(phone.number ?? '')) }
        : undefined,
    },
    token: text(formData.token),
    financial_institution: text(details.financial_institution),
  };
  return form;
}

/** Redirección que devuelve Mercado Pago (banco de PSE o recibo de Efecty): solo https. */
export function safeRedirectUrl(value?: string | null): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && !url.username && !url.password ? url.toString() : null;
  } catch {
    return null;
  }
}
