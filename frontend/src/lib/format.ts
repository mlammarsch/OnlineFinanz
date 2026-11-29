/**
 * Deutsche Formatierung fuer die Anzeige (F-UI-04, F-DES-05).
 *
 * Geldbetraege immer mit Vorzeichen (+/-), Datum als TT.MM.JJJJ, Datum und
 * Uhrzeit in Europe/Berlin (N-OPS-06) und die IBAN in Vierergruppen. Reine
 * Funktionen ohne DOM - Vitest prueft sie direkt. Es werden keine Farben,
 * Radien oder Abstaende beruehrt (F-DES-09).
 */

/** Zeitzone der Anzeige (N-OPS-06). */
export const TIME_ZONE = 'Europe/Berlin'

const currencyFormatters = new Map<string, Intl.NumberFormat>()

function currencyFormatter(currency: string): Intl.NumberFormat {
  const cached = currencyFormatters.get(currency)
  if (cached !== undefined) {
    return cached
  }
  // Vorzeichen immer (+/-) und deutsche Trennzeichen (F-DES-05).
  const formatter = new Intl.NumberFormat('de-DE', {
    style: 'currency',
    currency,
    signDisplay: 'always',
  })
  currencyFormatters.set(currency, formatter)
  return formatter
}

const dateFormatter = new Intl.DateTimeFormat('de-DE', {
  timeZone: TIME_ZONE,
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
})

const dateTimeFormatter = new Intl.DateTimeFormat('de-DE', {
  timeZone: TIME_ZONE,
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

const DATE_ONLY = /^(\d{4})-(\d{2})-(\d{2})$/

/**
 * Formatiert einen Betrag in Cent deutsch mit immer gesetztem Vorzeichen.
 *
 * @example formatAmount(123456, 'EUR') === '+1.234,56\u00A0€'
 * @example formatAmount(-5000, 'EUR') === '-50,00\u00A0€'
 */
export function formatAmount(cents: number, currency: string): string {
  return currencyFormatter(currency).format(cents / 100)
}

/**
 * Formatiert ein Datum als TT.MM.JJJJ.
 *
 * Reine Datumsangaben (`YYYY-MM-DD`) werden direkt zerlegt (keine
 * Zeitzonenverschiebung); Zeitstempel und `Date` werden auf Europe/Berlin
 * bezogen.
 */
export function formatDate(value: string | Date): string {
  if (typeof value === 'string') {
    const match = DATE_ONLY.exec(value)
    if (match !== null) {
      return `${match[3]}.${match[2]}.${match[1]}`
    }
  }
  return dateFormatter.format(toDate(value))
}

/** Formatiert Datum und Uhrzeit als `TT.MM.JJJJ, HH:MM` in Europe/Berlin. */
export function formatDateTime(value: string | Date): string {
  return dateTimeFormatter.format(toDate(value))
}

/**
 * Formatiert eine IBAN in Vierergruppen.
 *
 * Leerzeichen der Eingabe werden entfernt, die Ausgabe ist in Grossbuchstaben.
 */
export function formatIban(iban: string): string {
  const compact = iban.replace(/\s+/g, '').toUpperCase()
  return compact.replace(/(.{4})/g, '$1 ').trim()
}

/** Wandelt Zeichenkette oder `Date` in ein `Date`; ungueltige Werte bleiben roh. */
function toDate(value: string | Date): Date {
  return value instanceof Date ? value : new Date(value)
}
