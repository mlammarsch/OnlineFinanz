/**
 * Detailbereich der App-Shell (F-UI-01, F-DET-01, F-AUF-03).
 *
 * Zeigt die gewaehlte Einzelbuchung aus der Route
 * `/konten/:accountId/buchung/:transactionId` bzw.
 * `/gruppen/:groupId/buchung/:transactionId` oder den gewaehlten Auftrag aus
 * `/konten/:accountId/auftrag/:orderId`. Ohne Auswahl (Startseite,
 * Konten-/Gruppenbereich) erscheint der Hinweis "Buchung auswaehlen". Die
 * Fachlogik liegt in `features/detail/TransactionDetail` (T-130) und
 * `features/orders/OrderDetail` (T-135).
 *
 * Der Hinweis-Toast (F-DES-08) wird app-weit in `app/providers.tsx` ueber den
 * `ToastProvider` bereitgestellt (Improve-Eintrag T-130); hier ist keine eigene
 * Toast-Spalte mehr noetig. Der Konflikthinweis (F-CON-02) erscheint als
 * `position: fixed` unten ueber der Oberflaeche.
 */

import { useParams } from 'react-router'

import { SelectionDetail } from '../features/selection/SelectionDetail'
import { useSelection } from '../features/selection/useSelection'
import { TransactionDetail } from '../features/detail/TransactionDetail'
import { OrderDetail } from '../features/orders/OrderDetail'

/** Wandelt einen Routenparameter in eine positive Ganzzahl oder `NaN`. */
function toId(raw: string | undefined): number {
  const id = raw === undefined ? Number.NaN : Number(raw)
  return Number.isInteger(id) && id >= 1 ? id : Number.NaN
}

/** Detailbereich: Einzelbuchung, Auswahl oder Auftrag (F-DET-01/02, F-AUF-03). */
export default function DetailPane() {
  const { accountId, transactionId, orderId } = useParams()
  const { count } = useSelection()

  const account = toId(accountId)
  const order = toId(orderId)
  if (!Number.isNaN(order) && !Number.isNaN(account)) {
    return <OrderDetail accountId={account} orderId={order} />
  }

  const id = toId(transactionId)
  if (Number.isNaN(id)) {
    // Ohne geoeffnete Einzelbuchung zeigt der Detailbereich die Mehrfachauswahl
    // (F-DET-02), solange die Auswahl nicht leer ist; sonst den Hinweis.
    if (count > 0) {
      return <SelectionDetail />
    }
    return (
      <div className="flex h-full items-center justify-center p-6">
        <p className="text-body text-text-secondary">Buchung auswaehlen</p>
      </div>
    )
  }

  return <TransactionDetail transactionId={id} />
}
