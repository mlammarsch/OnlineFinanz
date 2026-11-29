/**
 * Zeile der Buchungsliste (F-BUC-04).
 *
 * Aufbau: Kontrollkaestchen (nur lokaler Auswahlzustand, keine Auswahlleiste -
 * die folgt in M6), Statusmarken (Vorgemerkt / Quelle), Gegenpartei halbfett,
 * Verwendungszweck einzeilig gekuerzt, Marker fuer Notiz/geprueft/abgestimmt
 * (nur Anzeige; das Umschalten in der Zeile folgt mit T-132), optional die
 * Kontokennzeichnung (Gruppenansicht, F-BUC-05) und der Betrag (nie gekuerzt,
 * Vorzeichen und Farbe ueber `Amount`, F-DES-05).
 *
 * Die Zeile ist im Touch-Modus mindestens 64 px hoch (F-MOB-03). Ein Klick auf
 * die Zeilenflaeche (nicht auf das Kaestchen) navigiert zur Detailroute.
 */

import { Check, CheckCheck, StickyNote } from 'lucide-react'

import { Amount } from '../../components/ui/Amount'
import { Badge } from '../../components/ui/Badge'
import { Checkbox } from '../../components/ui/Checkbox'
import type { TransactionRow as TransactionListRow } from '../../api/types'

/** Deutsche Kurzbezeichnung der Herkunft (Quelle) einer Buchung (F-BUC-04). */
const ORIGIN_LABELS: Readonly<Record<string, string>> = {
  fints: 'FinTS',
  csv: 'CSV',
  json: 'JSON',
  import: 'Import',
  datei: 'Datei',
}

function originLabel(origin: string): string {
  return ORIGIN_LABELS[origin] ?? origin.toUpperCase()
}

export interface TransactionRowProps {
  row: TransactionListRow
  selected: boolean
  onSelectChange: (id: number, checked: boolean) => void
  onOpen: (row: TransactionListRow) => void
  /** Kontokennzeichnung in der Gruppenansicht (F-BUC-05); sonst `null`. */
  accountName?: string | null
}

export function TransactionRow({ row, selected, onSelectChange, onOpen, accountName = null }: TransactionRowProps) {
  const counterparty = row.counterparty ?? row.purpose ?? '—'
  return (
    <li
      data-testid="transaction-row"
      className="flex items-stretch gap-2 border-b border-line px-3 touch:min-h-16"
    >
      <span className="flex items-center">
        <Checkbox
          label="Buchung auswaehlen"
          checked={selected}
          onChange={(event) => onSelectChange(row.id, event.target.checked)}
        />
      </span>

      <button
        type="button"
        onClick={() => onOpen(row)}
        className="flex min-w-0 flex-1 flex-col justify-center gap-0.5 py-2 text-left"
      >
        <span className="flex items-center gap-2">
          <span className="truncate text-body font-semibold">{counterparty}</span>
          {row.status === 'vorgemerkt' ? (
            <Badge variant="status" tone="warning">
              Vorgemerkt
            </Badge>
          ) : null}
          <Badge variant="status" tone="neutral">
            {originLabel(row.origin)}
          </Badge>
        </span>
        <span className="flex items-center gap-2">
          {accountName !== null && accountName !== '' ? (
            <span data-testid="row-account" className="shrink-0 text-small text-text-secondary">
              {accountName}
            </span>
          ) : null}
          <span data-testid="row-purpose" className="truncate text-small text-text-secondary">
            {row.purpose ?? ''}
          </span>
        </span>
      </button>

      <span className="flex items-center gap-2">
        <span className="flex items-center gap-1" aria-hidden="true">
          {row.has_note ? <StickyNote className="size-4 text-text-secondary" /> : null}
          {row.checked ? <Check className="size-4 text-success" /> : null}
          {row.reconciled ? <CheckCheck className="size-4 text-success" /> : null}
        </span>
        <span data-testid="row-amount" className="shrink-0">
          <Amount cents={row.amount_cents} currency={row.currency} />
        </span>
      </span>
    </li>
  )
}
