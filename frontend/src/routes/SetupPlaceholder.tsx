import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router'

interface SetupPlaceholderProps {
  /** Ueberschrift des Assistenten, z. B. "Bankkonto per FinTS verbinden". */
  title: string
}

/**
 * Platzhalter der Einrichtungsrouten (`/einrichten/*`, `/wiederherstellen`).
 *
 * Die drei Startseiten-Aktionen (F-UI-05) fuehren in M5 auf eigene Routen; der
 * jeweilige Assistent folgt in einer spaeteren Version (FinTS/Offline in M7,
 * Wiederherstellen in M8). Kein toter Schalter: die Route erklaert den Stand.
 */
export default function SetupPlaceholder({ title }: SetupPlaceholderProps) {
  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-2xl flex-col gap-4 p-4 md:p-6">
      <Link
        to="/"
        className="inline-flex items-center gap-2 self-start rounded-control px-2 py-1 text-body text-text-secondary touch:min-h-12"
      >
        <ArrowLeft aria-hidden="true" className="size-5" />
        Zurueck
      </Link>
      <h1 className="text-balance font-semibold">{title}</h1>
      <p className="text-body text-text-secondary">Dieser Assistent folgt in einer spaeteren Version.</p>
    </main>
  )
}
