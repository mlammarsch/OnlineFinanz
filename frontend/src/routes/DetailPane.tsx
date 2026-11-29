/**
 * Platzhalter des Detailbereichs (F-UI-01, F-DET-01). Der Inhalt folgt mit T-130.
 *
 * Geruest in Form der spaeteren Inhalte (Skeleton, F-DES-08): Kopfzeile und
 * Feldzeilen als ruhige Flaechen. Keine Schaltflaechen, keine Daten; nichts
 * aus M6/M7.
 */
export default function DetailPane() {
  return (
    <div className="flex h-full flex-col gap-3 p-4" aria-label="Details">
      <div className="h-6 w-32 animate-pulse rounded-control bg-surface-2" aria-hidden="true" />
      <div className="h-8 w-44 animate-pulse rounded-control bg-surface-2" aria-hidden="true" />
      <dl className="flex flex-col gap-3" aria-hidden="true">
        {[0, 1, 2, 3].map((index) => (
          <div key={index} className="flex flex-col gap-2">
            <div className="h-4 w-20 animate-pulse rounded-control bg-surface-2" />
            <div className="h-5 w-full animate-pulse rounded-control bg-surface-2" />
          </div>
        ))}
      </dl>
    </div>
  )
}
