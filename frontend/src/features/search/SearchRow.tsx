/**
 * Zeile der flachen Suchtrefferliste (F-SUC-01, F-DET-01).
 *
 * Aufbau wie `features/transactions/TransactionRow.tsx`: Kontrollkaestchen,
 * verdrahtet mit der gemeinsamen Auswahl (`features/selection`, F-SEL-01),
 * Statusmarke (Vorgemerkt / Quelle), Gegenpartei halbfett, Buchungsdatum,
 * optionale Kontokennzeichnung (Kontoname aus `useAccounts`), Verwendungszweck
 * einzeilig gekuerzt und der Betrag (nie gekuerzt, Vorzeichen/Farbe, F-DES-05).
 *
 * Die Zeile ist im Touch-Modus mindestens 64 px hoch (F-MOB-03). Ein Klick auf
 * die Zeilenflaeche (nicht auf Kaestchen) oeffnet die Detailroute.
 */

import { Amount } from '../../components/ui/Amount'
import { Badge } from '../../components/ui/Badge'
import { Checkbox } from '../../components/ui/Checkbox'
import type { SearchItem } from '../../api/types'
import { formatDate } from '../../lib/format'
import { useSelection } from '../selection/useSelection'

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

export interface SearchRowProps {
  row: SearchItem
  onOpen: (row: SearchItem) => void
  /** Kontokennzeichnung je Zeile (F-SUC-03/F-BUC-05); sonst `null`. */
  accountName?: string | null
}

export function SearchRow({ row, onOpen, accountName = null }: SearchRowProps) {
  const { isSelected, toggle } = useSelection()
  const counterparty = row.counterparty ?? row.purpose ?? '—'
  return (
    <li
      data-testid="search-row"
      data-transaction-id={row.id}
      className="flex items-stretch gap-2 border-b border-line px-3 touch:min-h-16"
    >
      <span className="flex items-center">
        <Checkbox
          label="Buchung auswaehlen"
          checked={isSelected(row.id)}
          onChange={(event) => toggle(row, event.target.checked)}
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
          <span data-testid="search-row-date" className="shrink-0 text-small text-text-secondary">
            {formatDate(row.booking_date)}
          </span>
          {accountName !== null && accountName !== '' ? (
            <span data-testid="search-row-account" className="shrink-0 text-small text-text-secondary">
              {accountName}
            </span>
          ) : null}
          <span data-testid="search-row-purpose" className="truncate text-small text-text-secondary">
            {row.purpose ?? ''}
          </span>
        </span>
      </button>

      <span className="flex items-center gap-2">
        <span data-testid="search-row-amount" className="shrink-0">
          <Amount cents={row.amount_cents} currency={row.currency} />
        </span>
      </span>
    </li>
  )
}
