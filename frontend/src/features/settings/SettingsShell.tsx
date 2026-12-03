import { Activity, AlertTriangle, ArrowLeft, FolderTree, Landmark, MonitorSmartphone } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useState } from 'react'
import { Link, Outlet, useLocation, useNavigate, useNavigationType } from 'react-router'

import { stackDirection, useIsStackLayout } from '../../app/StackNavigator'
import { cn, focusRing } from '../../components/ui/focusRing'

/**
 * Einstellungsbereich mit Unternavigation (F-UI-01, F-MOB-05, T-167).
 *
 * Der Bereich liegt ausserhalb der dreispaltigen Huelle: ab 768 px zeigt eine
 * Seitenleiste die Abschnitte (Banken, Bankfehler, Gruppen, Sitzungen, Status),
 * darunter rendert `<Outlet />` den gewaehlten Abschnitt. Unter 768 px laeuft
 * der Bereich als Stapel (F-MOB-05): die Uebersicht listet die Abschnitte,
 * jeder Schritt ist ein eigener Verlaufseintrag mit Zurueck-Schaltflaeche und
 * Slide-Uebergang (Richtung aus dem Navigationstyp). Nur Design-Tokens
 * (F-DES-09); UI-Texte Deutsch; Symbole nur Lucide (F-DES-07).
 *
 * Die Abschnitte selbst sind Einschubdateien (T-169/T-175/T-176/T-177); dieser
 * Rahmen stellt nur Navigation und Anordnung bereit.
 */

/** Wurzelpfad des Einstellungsbereichs. */
const SETTINGS_ROOT = '/einstellungen'

export interface SettingsSection {
  /** Zielpfad des Abschnitts. */
  to: string
  /** Beschriftung in der Unternavigation. */
  label: string
  /** Symbol (Lucide, F-DES-07). */
  icon: LucideIcon
}

/** Abschnitte der Einstellungen in Anzeigereihenfolge (F-UI-01). */
const SETTINGS_SECTIONS: readonly SettingsSection[] = [
  { to: `${SETTINGS_ROOT}/banken`, label: 'Banken', icon: Landmark },
  { to: `${SETTINGS_ROOT}/bankfehler`, label: 'Bankfehler', icon: AlertTriangle },
  { to: `${SETTINGS_ROOT}/gruppen`, label: 'Gruppen', icon: FolderTree },
  { to: `${SETTINGS_ROOT}/sitzungen`, label: 'Sitzungen', icon: MonitorSmartphone },
  { to: `${SETTINGS_ROOT}/status`, label: 'Status', icon: Activity },
]

/** Bewegungsklassen des Stapeluebergangs (150-250 ms, reduced-motion aus). */
const SLIDE_BASE =
  'transition-transform duration-[var(--duration-slow)] ease-[var(--ease-standard)] motion-reduce:transition-none'

/** Label der aktuellen Unterseite; ohne Treffer "Einstellungen". */
function sectionLabel(pathname: string): string {
  return SETTINGS_SECTIONS.find((section) => section.to === pathname)?.label ?? 'Einstellungen'
}

/** Unternavigation des Einstellungsbereichs (F-UI-01). */
function SettingsNav({ currentPath }: { currentPath: string }) {
  return (
    <nav aria-label="Einstellungen">
      <ul data-testid="settings-nav" className="flex flex-col gap-1">
        {SETTINGS_SECTIONS.map((section) => {
          const active = currentPath === section.to
          return (
            <li key={section.to}>
              <Link
                to={section.to}
                aria-current={active ? 'page' : undefined}
                className={cn(
                  'flex items-center gap-3 rounded-control px-3 py-2 text-body touch:min-h-12',
                  active
                    ? 'bg-surface-2 font-semibold text-text-primary'
                    : 'text-text-secondary hover:bg-surface-2 hover:text-text-primary',
                  focusRing,
                )}
              >
                <section.icon aria-hidden="true" className="size-5 shrink-0" />
                <span className="min-w-0 flex-1 truncate">{section.label}</span>
              </Link>
            </li>
          )
        })}
      </ul>
    </nav>
  )
}

/** Uebersicht des Einstellungsbereichs ohne gewaehlten Abschnitt (F-UI-01). */
function SettingsOverview() {
  return (
    <div className="flex max-w-2xl flex-col gap-2">
      <h2 className="text-balance font-semibold">Einstellungen</h2>
      <p className="text-body text-text-secondary">
        Waehlen Sie einen Bereich, um Banken, Bankfehler, Gruppen, Sitzungen oder den Status zu
        verwalten.
      </p>
    </div>
  )
}

/** Einstellungsbereich mit Unternavigation, Desktop-Seitenleiste und Mobil-Stapel. */
export function SettingsShell() {
  const isStack = useIsStackLayout()
  const location = useLocation()
  const navigate = useNavigate()
  const navigationType = useNavigationType()

  const isIndex = location.pathname === SETTINGS_ROOT
  const direction = stackDirection(navigationType)

  // Erster Verlaufseintrag wird nicht animiert (kein Slide beim Laden).
  const [initialKey] = useState(() => location.key)
  const animate = isStack && location.key !== initialKey

  // Zurueck-Schaltflaeche (F-MOB-05): im Verlauf zurueck, wenn es einen vorigen
  // Eintrag gibt; sonst zur Uebersicht bzw. aus dem Bereich heraus zur App.
  const goBack = (): void => {
    const state = window.history.state as { idx?: number } | null
    if ((state?.idx ?? 0) > 0) {
      navigate(-1)
    } else {
      navigate(isIndex ? '/' : SETTINGS_ROOT)
    }
  }

  const content = isIndex ? (isStack ? <SettingsNav currentPath={location.pathname} /> : <SettingsOverview />) : <Outlet />

  const main = (
    <main
      key={isStack ? location.key : 'settings-static'}
      data-testid="settings-content"
      className={cn(
        'flex min-h-0 flex-1 flex-col overflow-y-auto p-4 md:p-6',
        animate &&
          cn(SLIDE_BASE, direction === 'back' ? 'starting:-translate-x-full' : 'starting:translate-x-full'),
      )}
    >
      {content}
    </main>
  )

  if (isStack) {
    return (
      <div data-testid="settings-shell" className="flex h-dvh flex-col bg-background text-text-primary">
        <header className="flex shrink-0 items-center gap-2 border-b border-line bg-surface-1 px-3 py-2 pt-[calc(var(--spacing)*2+env(safe-area-inset-top))]">
          <button
            type="button"
            data-testid="settings-back"
            onClick={goBack}
            aria-label="Zurueck"
            className="inline-flex items-center rounded-control px-2 py-1 text-text-secondary touch:min-h-12 touch:min-w-12"
          >
            <ArrowLeft aria-hidden="true" className="size-5" />
          </button>
          <span data-testid="settings-title" className="truncate text-body font-semibold">
            {isIndex ? 'Einstellungen' : sectionLabel(location.pathname)}
          </span>
        </header>
        {main}
      </div>
    )
  }

  return (
    <div data-testid="settings-shell" className="flex h-dvh bg-background text-text-primary">
      <aside className="flex w-64 shrink-0 flex-col gap-4 border-r border-line bg-surface-1 p-4">
        <Link
          to="/"
          className="inline-flex items-center gap-2 self-start rounded-control px-2 py-1 text-body text-text-secondary touch:min-h-12"
        >
          <ArrowLeft aria-hidden="true" className="size-5" />
          Zur App
        </Link>
        <h1 data-testid="settings-title" className="text-balance font-semibold">
          Einstellungen
        </h1>
        <SettingsNav currentPath={location.pathname} />
      </aside>
      {main}
    </div>
  )
}
