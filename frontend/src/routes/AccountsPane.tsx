/**
 * Platzhalter der Kontenliste (F-UI-01, F-UI-03). Der Inhalt folgt mit T-127.
 *
 * Bewusst nur ein Geruest in Form der spaeteren Inhalte (Skeleton, F-DES-08):
 * Kopf, Gesamtsaldo und Kontokarten als ruhige Flaechen. Keine Schaltflaechen
 * und keine Daten; es wird nichts aus M6/M7 vorweggenommen.
 */
export default function AccountsPane() {
  return (
    <div className="flex h-full flex-col gap-3 p-4" aria-label="Konten">
      <div className="h-6 w-24 animate-pulse rounded-control bg-surface-2" aria-hidden="true" />
      <div className="h-8 w-40 animate-pulse rounded-control bg-surface-2" aria-hidden="true" />
      <ul className="flex flex-col gap-3" aria-hidden="true">
        {[0, 1, 2, 3].map((index) => (
          <li key={index} className="h-16 animate-pulse rounded-card bg-surface-2 touch:h-18" />
        ))}
      </ul>
    </div>
  )
}
