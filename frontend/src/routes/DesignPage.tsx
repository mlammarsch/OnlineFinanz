import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router'

/**
 * Platzhalter der Seite `/design` (F-DES-10). Der Inhalt folgt mit T-128.
 *
 * Im Entwicklungsmodus zeigt diese Seite spaeter alle Komponenten in Hell und
 * Dunkel. Bis dahin nur der Rahmen mit Rueckweg zur Kontenliste.
 */
export default function DesignPage() {
  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-3xl flex-col gap-4 p-4 md:p-6">
      <Link
        to="/"
        className="inline-flex items-center gap-2 self-start rounded-control px-2 py-1 text-body text-text-secondary touch:min-h-12"
      >
        <ArrowLeft aria-hidden="true" className="size-5" />
        Zurueck
      </Link>
      <h1 className="text-balance font-semibold">Design-Uebersicht</h1>
      <p className="text-body text-text-secondary">
        Die Uebersicht aller Komponenten in Hell und Dunkel folgt in einer spaeteren Version.
      </p>
    </main>
  )
}
