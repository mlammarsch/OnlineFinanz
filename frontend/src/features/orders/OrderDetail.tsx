/**
 * Detailansicht eines Termin- oder Dauerauftrags (F-AUF-03).
 *
 * Zeigt im Detailbereich alle Anzeigefelder nach F-AUF-02 (Empfaenger, IBAN,
 * Verwendungszweck, Betrag, Art, Intervall sowie naechste, erste und letzte
 * Ausfuehrung) und den Stand des letzten Abrufs (F-AUF-04). Es gibt bewusst
 * keine Bearbeitungs-, Aussetz- oder Loeschfunktion: Auftraege werden bei der
 * Bank nie geaendert (F-AUF-03).
 *
 * Die Daten kommen aus demselben Query-Key wie der Bereich
 * (`useStandingOrders`), sind beim Wechsel also schon geladen. Nur
 * Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07).
 */

import type { ReactNode } from 'react'

import type { StandingOrder } from '../../api/types'
import { Amount } from '../../components/ui/Amount'
import { Badge } from '../../components/ui/Badge'
import { Card } from '../../components/ui/Card'
import { Skeleton } from '../../components/ui/Skeleton'
import { formatDate, formatDateTime, formatIban } from '../../lib/format'
import { useOrdersHorizon } from './ordersSettings'
import { findOrder, useStandingOrders } from './useStandingOrders'

const DASH = '\u2014'

//: Anzeigetexte der Auftragsart (`StandingOrder.kind`, F-AUF-02).
const KIND_LABELS: Record<string, string> = {
  dauerauftrag: 'Dauerauftrag',
  terminauftrag: 'Terminauftrag',
}

function kindLabel(kind: string): string {
  return KIND_LABELS[kind] ?? kind
}

/** Eine Feldzeile mit Beschriftung und Wert. */
function Field({ name, children }: { name: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-small text-text-secondary">{name}</dt>
      <dd className="text-body break-words text-text-primary">{children}</dd>
    </div>
  )
}

function DetailSkeleton() {
  return (
    <div className="flex flex-col gap-4 p-4" aria-hidden="true">
      <Skeleton className="h-4 w-24" />
      <Skeleton className="h-8 w-44" />
      <Skeleton className="h-10 w-32" />
      <Skeleton className="h-40 w-full" />
    </div>
  )
}

export interface OrderDetailProps {
  accountId: number
  orderId: number
}

/** Details eines Auftrags im Detailbereich (F-AUF-02/03/04). */
export function OrderDetail({ accountId, orderId }: OrderDetailProps) {
  const { horizon } = useOrdersHorizon()
  const query = useStandingOrders(accountId, horizon)

  if (query.isPending) {
    return <DetailSkeleton />
  }

  const order: StandingOrder | undefined = findOrder(query.data, orderId)
  const fetchedAt = query.data?.fetched_at ?? null

  if (query.isError || order === undefined) {
    return (
      <div className="p-4">
        <p role="alert" className="text-body text-text-secondary">
          Dieser Auftrag ist nicht mehr verfuegbar.
        </p>
      </div>
    )
  }

  const currency = order.currency ?? 'EUR'
  const amount = -(order.amount_cents ?? 0)
  const interval = order.interval ?? (order.kind === 'terminauftrag' ? 'einmalig' : DASH)

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto p-4">
      <header className="flex flex-col gap-2">
        <span className="truncate text-small text-text-secondary">Termin- und Dauerauftraege</span>
        <div className="flex items-start justify-between gap-3">
          <h2 className="min-w-0 flex-1 text-balance font-semibold break-words">
            {order.counterparty ?? 'Unbekannter Empfaenger'}
          </h2>
          <Badge variant="status" tone="neutral">
            {kindLabel(order.kind)}
          </Badge>
        </div>
        <Amount cents={amount} currency={currency} size="total" />
      </header>

      <Card className="flex flex-col gap-4">
        <dl className="grid grid-cols-2 gap-4">
          <Field name="Art">{kindLabel(order.kind)}</Field>
          <Field name="Intervall">{interval}</Field>
          <Field name="Betrag">
            <Amount cents={amount} currency={currency} />
          </Field>
          <Field name="Empfaenger">{order.counterparty ?? DASH}</Field>
          <Field name="IBAN">
            {order.counterparty_iban === null ? DASH : formatIban(order.counterparty_iban)}
          </Field>
          <Field name="Naechste Ausfuehrung">
            {order.next_execution === null ? DASH : formatDate(order.next_execution)}
          </Field>
          <Field name="Erste Ausfuehrung">
            {order.first_execution === null ? DASH : formatDate(order.first_execution)}
          </Field>
          <Field name="Letzte Ausfuehrung">
            {order.last_execution === null ? DASH : formatDate(order.last_execution)}
          </Field>
          <Field name="Stand">{fetchedAt === null ? DASH : formatDateTime(fetchedAt)}</Field>
        </dl>
      </Card>

      <Card className="flex flex-col gap-2">
        <span className="text-small text-text-secondary">Verwendungszweck</span>
        <p className="text-body break-words whitespace-pre-wrap text-text-primary">
          {order.purpose === null || order.purpose === '' ? DASH : order.purpose}
        </p>
      </Card>

      <p className="text-small text-text-secondary">
        Auftraege werden nur angezeigt. Sie lassen sich hier nicht aendern oder loeschen.
      </p>
    </div>
  )
}

export default OrderDetail
