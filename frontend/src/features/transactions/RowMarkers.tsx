/**
 * Schaltbare Marker einer Buchungszeile (F-BUC-04, F-ABS-01/02, F-CON-01).
 *
 * Die Marker "geprueft" und "abgestimmt" sind Schaltflaechen mit `aria-pressed`
 * und `aria-label`; ein Klick sendet den **Zielwert** ueber die Haken aus
 * `mutations.ts` (T-130). Der Zielwert stammt aus dem zuletzt bestaetigten Stand
 * der Zeile (`row`), nicht aus der optimistischen Anzeige: schnelle Mehrfach-
 * klicks senden so denselben Wert (Setz-Semantik, F-CON-01) und laufen nicht
 * auseinander. Die Anzeige folgt dem Klick sofort (optimistisch) und nimmt ihn
 * bei einem Fehler wieder zurueck; der volle Konfliktdialog folgt in M6.
 *
 * Eine vorgemerkte Buchung laesst sich nicht abstimmen (F-ABS-01) - der Marker
 * "abgestimmt" ist dann nicht bedienbar. Der Notiz-Marker ist reine Anzeige.
 *
 * Nur Design-Tokens aus `styles/tokens.css` (F-DES-09), Symbole nur Lucide
 * (F-DES-07). Im Touch-Modus (F-MOB-01) ist jeder Marker als 48 x 48 px grosses
 * Ziel bedienbar und bleibt sichtbar (F-MOB-02; die Wisch-Aktionen folgen in M7).
 */

import { Check, CheckCheck, StickyNote } from 'lucide-react'
import type { ReactNode } from 'react'
import { useState } from 'react'

import type { TransactionRow as TransactionListRow } from '../../api/types'
import { cn, focusRing } from '../../components/ui/focusRing'
import { useSetChecked, useSetReconciled } from './mutations'

/** Status einer vorgemerkten Buchung; sie laesst sich nicht abstimmen (F-ABS-01). */
const PENDING_STATUS = 'vorgemerkt'

export interface RowMarkersProps {
  /** Die Buchungszeile mit den zuletzt bestaetigten Kennzeichen (F-BUC-04). */
  row: TransactionListRow
}

interface MarkerButtonProps {
  /** Barrierefreier Name (F-DES-06). */
  label: string
  /** Gesetztes Kennzeichen (`aria-pressed`). */
  pressed: boolean
  /** Sperrt das Element (laufende Anforderung oder fachlich nicht erlaubt). */
  disabled?: boolean
  onClick: () => void
  children: ReactNode
}

/** Eine Markerschaltflaeche mit sichtbarem Fokusrahmen und 48-px-Ziel im Touch-Modus. */
function MarkerButton({ label, pressed, disabled = false, onClick, children }: MarkerButtonProps) {
  return (
    <button
      type="button"
      aria-label={label}
      aria-pressed={pressed}
      disabled={disabled}
      onClick={onClick}
      className={cn(
        'inline-flex size-9 shrink-0 items-center justify-center rounded-control text-text-secondary transition-colors touch:size-12',
        'hover:bg-surface-2 disabled:cursor-not-allowed disabled:opacity-50',
        focusRing,
      )}
    >
      {children}
    </button>
  )
}

/** Markerspalte der Buchungszeile (F-BUC-04). */
export function RowMarkers({ row }: RowMarkersProps) {
  const setChecked = useSetChecked()
  const setReconciled = useSetReconciled()

  // Optimistische Anzeige: sofort der Zielwert, nach dem Serverstand synchronisiert.
  const [checked, setCheckedLocal] = useState(row.checked)
  const [reconciled, setReconciledLocal] = useState(row.reconciled)

  // Zuletzt bestaetigter Stand. Aendert der Serverstand (Refetch, SSE), wird die
  // optimistische Anzeige waehrend des Renderns angeglichen - das von React
  // empfohlene Muster, um Zustand bei geaenderten Eigenschaften zurueckzusetzen.
  const [confirmedChecked, setConfirmedChecked] = useState(row.checked)
  const [confirmedReconciled, setConfirmedReconciled] = useState(row.reconciled)

  if (confirmedChecked !== row.checked) {
    setConfirmedChecked(row.checked)
    setCheckedLocal(row.checked)
  }
  if (confirmedReconciled !== row.reconciled) {
    setConfirmedReconciled(row.reconciled)
    setReconciledLocal(row.reconciled)
  }

  const isPending = row.status === PENDING_STATUS

  const toggleChecked = () => {
    const next = !row.checked
    setCheckedLocal(next)
    setChecked.mutate(
      { id: row.id, value: next },
      { onError: () => setCheckedLocal(confirmedChecked) },
    )
  }

  const toggleReconciled = () => {
    const next = !row.reconciled
    setReconciledLocal(next)
    setReconciled.mutate(
      { id: row.id, value: next },
      { onError: () => setReconciledLocal(confirmedReconciled) },
    )
  }

  return (
    <span data-testid="row-markers" className="flex items-center gap-1">
      {row.has_note ? (
        <StickyNote aria-hidden="true" className="size-4 shrink-0 text-text-secondary" />
      ) : null}
      <MarkerButton
        label="Geprueft"
        pressed={checked}
        disabled={setChecked.isPending}
        onClick={toggleChecked}
      >
        <Check
          aria-hidden="true"
          className={cn('size-4', checked ? 'text-success' : 'text-text-secondary opacity-40')}
          strokeWidth={checked ? 3 : 2}
        />
      </MarkerButton>
      <MarkerButton
        label="Abgestimmt"
        pressed={reconciled}
        disabled={isPending || setReconciled.isPending}
        onClick={toggleReconciled}
      >
        <CheckCheck
          aria-hidden="true"
          className={cn('size-4', reconciled ? 'text-success' : 'text-text-secondary opacity-40')}
          strokeWidth={reconciled ? 3 : 2}
        />
      </MarkerButton>
    </span>
  )
}
