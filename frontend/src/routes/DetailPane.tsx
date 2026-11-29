/**
 * Detailbereich der App-Shell (F-UI-01, F-DET-01).
 *
 * Zeigt die gewaehlte Einzelbuchung aus der Route
 * `/konten/:accountId/buchung/:transactionId` bzw.
 * `/gruppen/:groupId/buchung/:transactionId`. Ohne Auswahl (Startseite,
 * Konten-/Gruppenbereich) erscheint der Hinweis "Buchung auswaehlen". Die
 * Fachlogik liegt in `features/detail/TransactionDetail` (T-130).
 *
 * Der Hinweis-Toast (F-DES-08) ist hier ueber einen eigenen `ToastProvider`
 * eingebunden, weil die App-Shell (T-124) bisher keinen app-weiten Provider
 * traegt; der Konflikthinweis (F-CON-02) erscheint als `position: fixed` unten
 * ueber der Oberflaeche. Eine app-weite Einbindung in `app/providers.tsx` waere
 * der naechste Schritt (siehe Improve-Queue) und ist hier bewusst nicht
 * vorweggenommen.
 */

import { useParams } from 'react-router'

import { ToastProvider } from '../components/ui/Toast'
import { TransactionDetail } from '../features/detail/TransactionDetail'

/** Detailbereich: Einzelbuchung oder Auswahlhinweis (F-DET-01). */
export default function DetailPane() {
  const { transactionId } = useParams()
  const id = transactionId === undefined ? Number.NaN : Number(transactionId)

  if (!Number.isInteger(id) || id < 1) {
    return (
      <div className="flex h-full items-center justify-center p-6">
        <p className="text-body text-text-secondary">Buchung auswaehlen</p>
      </div>
    )
  }

  return (
    <ToastProvider>
      <TransactionDetail transactionId={id} />
    </ToastProvider>
  )
}
