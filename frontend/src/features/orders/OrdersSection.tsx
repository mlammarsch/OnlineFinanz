/**
 * Bereich "Termin- und Dauerauftraege" ueber der Buchungsliste (F-AUF-01..05).
 *
 * Je FinTS-Konto zeigt der standardmaessig zugeklappte Bereich die Vorschau der
 * naechsten Ausfuehrungen: den gewaehlten Zeitraum ("naechste 30/60/90 Tage",
 * immer sichtbar, F-AUF-01), die Summe der Ausfuehrungen in Klammern und den
 * daraus erwarteten Saldo. Die Summe ist negativ, weil jeder Termin- oder
 * Dauerauftrag eine ausgehende Zahlung ist (Mockup 1).
 *
 * Aufgeklappt steht der Stand des letzten Abrufs mit Zeitstempel (F-AUF-04) und
 * die Liste der aktiven Auftraege mit Empfaenger, IBAN, Verwendungszweck,
 * Betrag, Art, Intervall sowie naechster, erster und letzter Ausfuehrung
 * (F-AUF-02); die Reihenfolge kommt sortiert vom Server (naechste Ausfuehrung,
 * NULL zuletzt). Ein Klick oeffnet die Details im Detailbereich (F-AUF-03);
 * Bearbeiten oder Loeschen gibt es nicht.
 *
 * Der Zeitraum ist eine reine Anzeige-Einstellung im Browser (`ordersSettings`).
 * Liefert die Bank keine Auftraege, steht der feste Klartext "Keine
 * Auftragsdaten von der Bank verfuegbar" (F-AUF-05); bei Datei-Konten entfaellt
 * der Bereich ganz. Nur Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07),
 * keine Funktion nur per Mouseover (F-MOB-09).
 */

import * as CollapsiblePrimitive from '@radix-ui/react-collapsible'
import { ChevronDown, ChevronRight } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router'

import type { AccountStandingOrders, StandingOrder, StandingOrderHorizon } from '../../api/types'
import { Amount } from '../../components/ui/Amount'
import { AdaptiveMenu } from '../../components/ui/AdaptiveMenu'
import { cn, focusRing } from '../../components/ui/focusRing'
import { Skeleton } from '../../components/ui/Skeleton'
import { formatDate, formatDateTime, formatIban } from '../../lib/format'
import { horizonLabel, ORDERS_HORIZONS, useOrdersHorizon } from './ordersSettings'
import { useStandingOrders } from './useStandingOrders'

const DASH = '\u2014'

//: Anzeigetexte der Auftragsart (`StandingOrder.kind`, F-AUF-02).
const KIND_LABELS: Record<string, string> = {
  dauerauftrag: 'Dauerauftrag',
  terminauftrag: 'Terminauftrag',
}

/** Fester Klartext ohne Auftragsdaten (F-AUF-05, Wortlaut aus dem Service). */
const UNAVAILABLE_MESSAGE = 'Keine Auftragsdaten von der Bank verfuegbar'

function kindLabel(kind: string): string {
  return KIND_LABELS[kind] ?? kind
}

/** Betrag eines Auftrags als ausgehende Zahlung (negativ, Mockup 1). */
function outgoingCents(order: StandingOrder): number {
  return -(order.amount_cents ?? 0)
}

/** Zeile "erste/letzte Ausfuehrung" nur bei befristeten Auftraegen (F-AUF-02). */
function ExecutionLine({ order }: { order: StandingOrder }) {
  const parts: string[] = []
  if (order.first_execution !== null) {
    parts.push(`erste ${formatDate(order.first_execution)}`)
  }
  if (order.last_execution !== null) {
    parts.push(`letzte ${formatDate(order.last_execution)}`)
  }
  if (parts.length === 0) {
    return null
  }
  return <span className="text-small text-text-secondary">{parts.join(' \u00b7 ')}</span>
}

/** Eine Auftragszeile mit allen Anzeigefeldern (F-AUF-02). */
function OrderRow({ order, onOpen }: { order: StandingOrder; onOpen: (order: StandingOrder) => void }) {
  const currency = order.currency ?? 'EUR'
  return (
    <li>
      <button
        type="button"
        data-testid="order-row"
        onClick={() => onOpen(order)}
        className={cn(
          'flex w-full flex-col gap-1 border-b border-line px-4 py-2 text-left',
          'hover:bg-surface-2 focus-visible:bg-surface-2',
          'touch:min-h-12',
          focusRing,
        )}
      >
        <span className="flex items-baseline justify-between gap-2">
          <span className="min-w-0 flex-1 truncate text-body font-medium text-text-primary">
            {order.counterparty ?? DASH}
          </span>
          <Amount cents={outgoingCents(order)} currency={currency} />
        </span>
        <span className="flex flex-wrap gap-x-2 text-small text-text-secondary">
          <span>{kindLabel(order.kind)}</span>
          {order.interval === null ? null : (
            <span>
              {DASH} {order.interval}
            </span>
          )}
        </span>
        {order.purpose === null || order.purpose === '' ? null : (
          <span className="truncate text-small text-text-secondary">{order.purpose}</span>
        )}
        {order.counterparty_iban === null ? null : (
          <span className="truncate text-small text-text-secondary">{formatIban(order.counterparty_iban)}</span>
        )}
        <span className="flex flex-wrap gap-x-2 text-small text-text-secondary">
          <span>naechste {order.next_execution === null ? DASH : formatDate(order.next_execution)}</span>
          <ExecutionLine order={order} />
        </span>
      </button>
    </li>
  )
}

/** Kopfbereich: Titel, Zeitraumwahl und Vorschau (F-AUF-01). */
function OrdersHeader({
  open,
  horizon,
  onHorizonChange,
  projection,
}: {
  open: boolean
  horizon: StandingOrderHorizon
  onHorizonChange: (horizon: StandingOrderHorizon) => void
  projection: AccountStandingOrders['projection']
}) {
  const currency = 'EUR'
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 bg-surface-2 px-4 py-2">
      <CollapsiblePrimitive.Trigger asChild>
        <button
          type="button"
          data-testid="orders-toggle"
          aria-label="Termin- und Dauerauftraege ein- oder ausklappen"
          className={cn(
            'flex items-center gap-1 rounded-control px-1 py-1 text-left',
            'hover:bg-surface-3 touch:min-h-12',
            focusRing,
          )}
        >
          {open ? (
            <ChevronDown aria-hidden="true" className="size-4 shrink-0 text-text-secondary" />
          ) : (
            <ChevronRight aria-hidden="true" className="size-4 shrink-0 text-text-secondary" />
          )}
          <span className="text-small font-semibold uppercase text-text-secondary">
            Termin- und Dauerauftraege
          </span>
        </button>
      </CollapsiblePrimitive.Trigger>

      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-small text-text-secondary">
        <AdaptiveMenu
          label="Vorschau-Zeitraum"
          sheetTitle="Vorschau-Zeitraum"
          trigger={
            <button
              type="button"
              data-testid="orders-horizon"
              className={cn(
                'flex items-center gap-1 rounded-control border border-line px-2 py-0.5 text-small text-text-primary',
                'hover:bg-surface-3 touch:min-h-12',
                focusRing,
              )}
            >
              {horizonLabel(horizon)}
              <ChevronDown aria-hidden="true" className="size-3.5 shrink-0" />
            </button>
          }
          items={ORDERS_HORIZONS.map((value) => ({
            label: horizonLabel(value),
            onSelect: () => onHorizonChange(value),
          }))}
        />
        {projection === null || projection === undefined ? null : (
          <>
            <span className="flex items-center gap-1" data-testid="orders-sum">
              <span aria-hidden="true">(</span>
              <Amount cents={projection.sum_cents} currency={currency} />
              <span aria-hidden="true">)</span>
            </span>
            <span className="flex items-center gap-1" data-testid="orders-balance">
              <span className="sr-only">Erwarteter Saldo</span>
              <Amount cents={projection.expected_balance_cents} currency={currency} />
            </span>
          </>
        )}
      </div>
    </div>
  )
}

/** Platzhalter waehrend der Abfrage; haelt die Hoehe stabil (F-DES-08). */
function OrdersSectionSkeleton() {
  return (
    <div
      data-testid="orders-section-loading"
      aria-hidden="true"
      className="flex items-center justify-between gap-3 border-b border-line bg-surface-2 px-4 py-2"
    >
      <Skeleton className="h-4 w-48" />
      <Skeleton className="h-4 w-32" />
    </div>
  )
}

/** Bereich "Termin- und Dauerauftraege" eines FinTS-Kontos (F-AUF-01..05). */
export function OrdersSection() {
  const { accountId } = useParams()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)

  const id = accountId === undefined ? Number.NaN : Number(accountId)
  const valid = Number.isInteger(id) && id >= 1
  const { horizon, setHorizon } = useOrdersHorizon()
  const query = useStandingOrders(valid ? id : 0, horizon)

  const orders = useMemo(() => query.data?.orders ?? [], [query.data])

  // Gruppenbereich oder ungueltige Konto-ID: kein Auftragsbereich.
  if (!valid) {
    return null
  }

  const openDetail = (order: StandingOrder) => {
    navigate(`/konten/${id}/auftrag/${order.id}`)
  }

  if (query.isPending) {
    return <OrdersSectionSkeleton />
  }

  // Fehler: der Bereich bleibt aus, die Buchungsliste funktioniert weiter.
  if (query.isError || query.data === undefined) {
    return null
  }

  const data = query.data

  // Datei-Konto: der Bereich entfaellt ganz (F-AUF-05).
  if (data.status === 'none') {
    return null
  }

  // FinTS-Konto ohne Auftraege: fester Klartext (F-AUF-05).
  if (data.status === 'unavailable') {
    return (
      <section
        data-testid="orders-section"
        aria-label="Termin- und Dauerauftraege"
        className="border-b border-line bg-surface-2"
      >
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2">
          <span className="text-small font-semibold uppercase text-text-secondary">
            Termin- und Dauerauftraege
          </span>
          <span data-testid="orders-unavailable" className="text-small text-text-secondary">
            {data.message ?? UNAVAILABLE_MESSAGE}
          </span>
        </div>
      </section>
    )
  }

  return (
    <section
      data-testid="orders-section"
      aria-label="Termin- und Dauerauftraege"
      className="border-b border-line"
    >
      <CollapsiblePrimitive.Root open={open} onOpenChange={setOpen}>
        <OrdersHeader
          open={open}
          horizon={horizon}
          onHorizonChange={setHorizon}
          projection={data.projection}
        />
        <CollapsiblePrimitive.Content
          className={cn(
            'grid grid-rows-[1fr] transition-[grid-template-rows] duration-[var(--duration-slow)] ease-[var(--ease-standard)]',
            'starting:grid-rows-[0fr] motion-reduce:transition-none',
          )}
        >
          <div className="overflow-hidden">
            {data.fetched_at === null ? null : (
              <p
                data-testid="orders-stand"
                className="border-b border-line px-4 py-1 text-small text-text-secondary"
              >
                Stand: {formatDateTime(data.fetched_at)}
              </p>
            )}
            <ul data-testid="orders-list">
              {orders.map((order) => (
                <OrderRow key={order.id} order={order} onOpen={openDetail} />
              ))}
            </ul>
          </div>
        </CollapsiblePrimitive.Content>
      </CollapsiblePrimitive.Root>
    </section>
  )
}

export default OrdersSection
