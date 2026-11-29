/**
 * Platzhalter der Buchungsliste (F-UI-01, F-BUC-01). Der Inhalt folgt mit T-129.
 *
 * Geruest in Form der spaeteren Inhalte (Skeleton, F-DES-08): Listekopf und
 * Tageszeilen als ruhige Flaechen. Keine Schaltflaechen, keine Daten; nichts
 * aus M6/M7.
 */
export default function TransactionsPane() {
  return (
    <div className="flex h-full flex-col gap-3 p-4" aria-label="Buchungen">
      <div className="flex items-center gap-3" aria-hidden="true">
        <div className="size-10 animate-pulse rounded-pill bg-surface-2" />
        <div className="flex flex-col gap-2">
          <div className="h-5 w-40 animate-pulse rounded-control bg-surface-2" />
          <div className="h-4 w-24 animate-pulse rounded-control bg-surface-2" />
        </div>
      </div>
      <ul className="flex flex-col gap-2" aria-hidden="true">
        {[0, 1, 2, 3, 4, 5].map((index) => (
          <li key={index} className="h-12 animate-pulse rounded-control bg-surface-2 touch:h-16" />
        ))}
      </ul>
    </div>
  )
}
