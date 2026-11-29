/**
 * Startseite ohne Konten (F-UI-05, T-136).
 *
 * Erscheint statt der leeren Kontenliste, solange kein Konto eingerichtet ist
 * (`GET /api/app-info` liefert `has_accounts === false`; der Kontenbereich
 * bindet die Komponente ein). Sie bietet die drei Einstiege aus F-UI-05 als
 * grosse Aktionen:
 *
 * - "Bankkonto per FinTS verbinden" -> `/einrichten/fints` (F-KTO-05a),
 * - "Offline-Konto anlegen und Datei importieren" -> `/einrichten/offline`
 *   (F-KTO-05b),
 * - "Backup wiederherstellen" -> `/wiederherstellen` (F-BAK-04).
 *
 * Nur im Entwicklungsmodus erscheint zusaetzlich "Demo-Daten laden"
 * (`POST /api/dev/demo`); nach Erfolg werden die Konten- und die
 * App-Info-Abfrage neu geladen. Die Assistenten selbst folgen in M7/M8 - die
 * Aktionen fuehren deshalb auf eigene Routen mit Hinweis (plan.md), keine
 * toten Schaltflaechen. Nur Design-Tokens (F-DES-09), Symbole aus Lucide
 * (F-DES-07), UI-Texte Deutsch.
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { FileUp, History, Landmark, Sparkles, type LucideIcon } from 'lucide-react'
import { Link } from 'react-router'

import { apiFetch, ApiError } from '../../api/client'
import { queryKeys } from '../../api/keys'
import { Button } from '../../components/ui/Button'
import { cn, focusRing } from '../../components/ui/focusRing'

/** Antwort von `POST /api/dev/demo`: die IDs der angelegten Konten (F-UI-05). */
interface DemoSeedResponse {
  accounts: number[]
}

interface StartAction {
  /** Zielroute des Einstiegs (eigene Route mit Hinweis in M5). */
  to: string
  /** Lucide-Symbol der Aktion (F-DES-07). */
  icon: LucideIcon
  /** Beschriftung, Wortlaut aus F-UI-05. */
  title: string
  /** Kurze Erklaerung unter der Beschriftung. */
  description: string
  /** Stabiler Testhaken der Aktion. */
  testId: string
}

/** Die drei Einstiege der Startseite (F-UI-05), Wortlaut aus der SPEC. */
const START_ACTIONS: readonly StartAction[] = [
  {
    to: '/einrichten/fints',
    icon: Landmark,
    title: 'Bankkonto per FinTS verbinden',
    description: 'Salden und Umsaetze deiner Bank lesend abrufen (F-KTO-05a).',
    testId: 'start-action-fints',
  },
  {
    to: '/einrichten/offline',
    icon: FileUp,
    title: 'Offline-Konto anlegen und Datei importieren',
    description: 'Kontobewegungen aus einer CSV- oder JSON-Datei einlesen (F-KTO-05b).',
    testId: 'start-action-offline',
  },
  {
    to: '/wiederherstellen',
    icon: History,
    title: 'Backup wiederherstellen',
    description: 'Einen vorhandenen Bestand aus einer Sicherung zurueckholen (F-BAK-04).',
    testId: 'start-action-restore',
  },
] as const

/** Eine grosse Aktion als Link-Karte (F-UI-05, Trefferflaeche 72 px im Touch). */
function ActionLink({ action }: { action: StartAction }) {
  const Icon = action.icon
  return (
    <li className="list-none">
      <Link
        to={action.to}
        data-testid={action.testId}
        className={cn(
          'flex items-start gap-3 rounded-card border border-line bg-surface-1 p-4 shadow-card',
          'transition-colors hover:bg-surface-2 touch:min-h-18',
          focusRing,
        )}
      >
        <span
          aria-hidden="true"
          className="flex size-10 shrink-0 items-center justify-center rounded-pill bg-surface-2 text-accent"
        >
          <Icon className="size-5" />
        </span>
        <span className="flex flex-col gap-1">
          <span className="text-body font-semibold text-text-primary">{action.title}</span>
          <span className="text-small text-text-secondary">{action.description}</span>
        </span>
      </Link>
    </li>
  )
}

export interface StartPageProps {
  /** Entwicklungsmodus aus `GET /api/app-info` (F-UI-05, T-117). */
  devMode: boolean
}

/**
 * Leerzustand der Kontenliste: Erklaerung und die drei Startaktionen (F-UI-05).
 *
 * `devMode` steuert allein die zusaetzliche Demo-Aktion; die drei festen
 * Aktionen erscheinen immer.
 */
export function StartPage({ devMode }: StartPageProps) {
  const queryClient = useQueryClient()

  const demo = useMutation({
    mutationFn: () => apiFetch<DemoSeedResponse>('/api/dev/demo', { method: 'POST' }),
    onSuccess: async () => {
      // Nach dem Laden die Konten neu holen (F-UI-05) und die App-Info
      // auffrischen, damit die Startseite der Liste weicht.
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.accounts.root }),
        queryClient.invalidateQueries({ queryKey: queryKeys.appInfo() }),
      ])
    },
  })

  const demoError =
    demo.error instanceof ApiError
      ? demo.error.message
      : demo.error !== null
        ? 'Die Demo-Daten konnten nicht geladen werden.'
        : null

  return (
    <main
      data-testid="start-page"
      className="flex h-full flex-col gap-4 overflow-y-auto p-4 touch:gap-6"
    >
      <div className="flex flex-col gap-2">
        <h1 className="text-balance font-semibold text-text-primary">Willkommen bei der Finanzuebersicht</h1>
        <p className="text-body text-text-secondary">
          Hier sammelst du die Salden und Buchungen aller deiner Konten an einem Ort. Es ist noch kein Konto
          eingerichtet.
        </p>
      </div>

      <p className="text-body font-semibold text-text-primary">Waehle einen Weg, um zu starten:</p>

      <ul className="flex flex-col gap-3">
        {START_ACTIONS.map((action) => (
          <ActionLink key={action.testId} action={action} />
        ))}
      </ul>

      {devMode ? (
        <div
          data-testid="demo-section"
          className="mt-2 flex flex-col gap-2 rounded-card border border-line bg-surface-2 p-4"
        >
          <span className="flex items-center gap-2 text-small font-semibold text-text-secondary">
            <Sparkles aria-hidden="true" className="size-4" />
            Entwicklungsmodus
          </span>
          <p className="text-small text-text-secondary">
            Zu Testzwecken kannst du einen erfundenen Demo-Bestand laden. Das ist nur im Entwicklungsmodus
            sichtbar.
          </p>
          <Button
            variant="secondary"
            data-testid="demo-load"
            onClick={() => demo.mutate()}
            disabled={demo.isPending}
          >
            {demo.isPending ? 'Demo-Daten werden geladen ...' : 'Demo-Daten laden'}
          </Button>
          {demoError !== null ? (
            <p role="alert" className="text-small text-error">
              {demoError}
            </p>
          ) : null}
        </div>
      ) : null}
    </main>
  )
}
