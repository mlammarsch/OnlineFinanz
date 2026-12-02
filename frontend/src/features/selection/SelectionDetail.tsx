/**
 * Detailbereich der Mehrfachauswahl (T-154, F-DET-02, F-SEL-03).
 *
 * `routes/DetailPane.tsx` zeigt diese Ansicht, solange die Auswahl nicht leer ist
 * und keine Einzelbuchung (und kein Auftrag) geoeffnet wurde. Sie nennt
 * "Auswahl (n)", die Summe gross und traegt die Aktionen aus F-SEL-03
 * ({@link BatchActions}).
 *
 * Im Touch-Modus liegt der Detailbereich in einem eigenen Stapelschritt und ist
 * ohne Auswahl einer Buchung nicht sichtbar; die Aktionen erscheinen dort als
 * Bottom-Sheet aus der Auswahlleiste (F-MOB-06). Deshalb zeigt diese Ansicht im
 * Touch-Modus nur Kopf und Summe mit einem Hinweis auf die Leiste; nur auf dem
 * Desktop werden die Aktionen hier gerendert. Damit gibt es nie zwei
 * gleichzeitige Aktionsbereiche. Nur Design-Tokens (F-DES-09).
 */

import { Amount } from '../../components/ui/Amount'
import { useIsTouch } from '../../components/ui/hooks/useIsTouch'
import { BatchActions } from './BatchActions'
import { useSelection } from './useSelection'

export function SelectionDetail() {
  const { count, summary } = useSelection()
  const isTouch = useIsTouch()

  return (
    <div
      data-testid="selection-detail"
      role="region"
      aria-label="Auswahl-Details"
      className="flex h-full flex-col gap-4 overflow-y-auto p-4"
    >
      <div className="flex flex-col gap-1">
        <h2 data-testid="selection-detail-count" className="text-body font-semibold text-text-primary">
          Auswahl ({count})
        </h2>
        {summary.total !== null ? (
          <span data-testid="selection-detail-sum">
            <Amount
              cents={summary.total.amountCents}
              currency={summary.total.currency}
              size="total"
            />
          </span>
        ) : null}
        {summary.foreign.map((total) => (
          <span
            key={total.currency}
            data-testid="selection-detail-foreign"
            className="flex items-center gap-1 text-small text-text-secondary"
          >
            Fremdwaehrung
            <Amount cents={total.amountCents} currency={total.currency} />
          </span>
        ))}
      </div>

      {isTouch ? (
        <p className="text-small text-text-secondary">
          Die Aktionen finden sich in der Auswahlleiste.
        </p>
      ) : (
        <BatchActions />
      )}
    </div>
  )
}

export default SelectionDetail
