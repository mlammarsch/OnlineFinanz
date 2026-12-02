/* eslint-disable react-refresh/only-export-components --
 * Bewusst unterdrueckt: providers.tsx traegt neben den Komponenten die reinen
 * Theme-Funktionen (F-UI-02), damit die Theme-Aufloesung ohne DOM in Vitest
 * geprueft werden kann. Ohne die Ausnahme warnt react-refresh bei jedem
 * Nicht-Komponenten-Export aus einer Komponentendatei. */
import { QueryClientProvider } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'

import { queryClient } from '../api/queryClient'
import { ToastProvider } from '../components/ui/Toast'
import { TanDialog, TanPromptProvider } from '../features/sync/TanDialog'
import { useTanPrompt } from '../features/sync/useTanPrompt'
import { EVENTS_URL, useServerEvents } from '../hooks/useServerEvents'

/**
 * Theme-Grundlage der Oberflaeche (F-UI-02).
 *
 * Standard ist `system` (folgt der Systemeinstellung). Der Nutzer kann auf
 * `light` oder `dark` umschalten; die Wahl liegt in `localStorage` und ueberlebt
 * einen Neustart. Der aufgeloeste Modus setzt die Klasse `.dark` auf `<html>`
 * (siehe `frontend/src/styles/tokens.css`). Ein Inline-Skript in `index.html`
 * setzt die Klasse schon vor dem ersten Bild (kein Aufblitzen).
 */

/** Gespeicherte und angezeigte Theme-Wahl des Nutzers. */
export type ThemePreference = 'light' | 'dark' | 'system'

/** Aufgeloester Modus, der auf `<html>` angewendet wird. */
export type ResolvedTheme = 'light' | 'dark'

/** Schluessel der Wahl in `localStorage`; muss zum Inline-Skript in index.html passen. */
export const THEME_STORAGE_KEY = 'finue.theme'

/** Medienabfrage der Systemeinstellung. */
export const DARK_MEDIA_QUERY = '(prefers-color-scheme: dark)'

/** Prueft, ob ein Wert eine gueltige Theme-Wahl ist (F-UI-02). */
export function isThemePreference(value: unknown): value is ThemePreference {
  return value === 'light' || value === 'dark' || value === 'system'
}

/**
 * Loest die Wahl zu einem konkreten Modus auf (F-UI-02).
 *
 * `system` folgt der Systemeinstellung; `light`/`dark` erzwingen den Modus.
 * Reine Funktion ohne DOM - Vitest prueft sie direkt.
 */
export function resolveTheme(preference: ThemePreference, systemPrefersDark: boolean): ResolvedTheme {
  if (preference === 'system') {
    return systemPrefersDark ? 'dark' : 'light'
  }
  return preference
}

/** Liest die gespeicherte Wahl; ohne Treffer oder ohne `localStorage` `system`. */
function readStoredPreference(): ThemePreference {
  if (typeof window === 'undefined') {
    return 'system'
  }
  try {
    const stored = window.localStorage.getItem(THEME_STORAGE_KEY)
    return isThemePreference(stored) ? stored : 'system'
  } catch {
    // Privater Modus oder gesperrter Speicher: Systemeinstellung bleibt.
    return 'system'
  }
}

/** Aktuelle Systemeinstellung; `false`, wenn nicht abfragbar. */
function systemPrefersDark(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false
  }
  return window.matchMedia(DARK_MEDIA_QUERY).matches
}

interface ThemeContextValue {
  preference: ThemePreference
  resolved: ResolvedTheme
  setPreference: (preference: ThemePreference) => void
}

const ThemeContext = createContext<ThemeContextValue | null>(null)

/**
 * Stellt die Theme-Wahl bereit und wendet sie auf `<html>` an (F-UI-02).
 *
 * Beobachtet die Systemeinstellung, solange `system` gewaehlt ist, und haelt
 * die Klasse `.dark` aktuell.
 */
export function ThemeProvider({ children }: { children: ReactNode }) {
  const [preference, setPreferenceState] = useState<ThemePreference>(readStoredPreference)
  const [prefersDark, setPrefersDark] = useState<boolean>(systemPrefersDark)

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return
    }
    const media = window.matchMedia(DARK_MEDIA_QUERY)
    const listener = (event: MediaQueryListEvent): void => setPrefersDark(event.matches)
    media.addEventListener('change', listener)
    return () => media.removeEventListener('change', listener)
  }, [])

  const resolved = resolveTheme(preference, prefersDark)

  useEffect(() => {
    const root = document.documentElement
    root.classList.toggle('dark', resolved === 'dark')
    root.style.colorScheme = resolved
  }, [resolved])

  const setPreference = useCallback((next: ThemePreference) => {
    setPreferenceState(next)
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, next)
    } catch {
      // Speichern nicht moeglich: die Wahl gilt dann nur fuer diese Sitzung.
    }
  }, [])

  const value = useMemo<ThemeContextValue>(
    () => ({ preference, resolved, setPreference }),
    [preference, resolved, setPreference],
  )

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

/** Zugriff auf Theme-Wahl und Umschalter (nur innerhalb von {@link ThemeProvider}). */
export function useTheme(): ThemeContextValue {
  const value = useContext(ThemeContext)
  if (value === null) {
    throw new Error('useTheme muss innerhalb von <ThemeProvider> verwendet werden.')
  }
  return value
}

const THEME_OPTIONS: readonly { value: ThemePreference; label: string }[] = [
  { value: 'light', label: 'Hell' },
  { value: 'dark', label: 'Dunkel' },
  { value: 'system', label: 'System' },
]

/**
 * Umschalter Hell/Dunkel/System (F-UI-02).
 *
 * Drei Schaltflaechen mit sichtbarer Beschriftung (F-MOB-09: keine Funktion nur
 * per Mouseover); im Touch-Modus erfuellen sie die Mindestgroesse (F-MOB-02).
 */
export function ThemeSwitcher() {
  const { preference, setPreference } = useTheme()
  return (
    <div
      role="group"
      aria-label="Farbschema"
      className="flex items-center gap-1 rounded-control border border-line bg-surface-2 p-0.5 touch:gap-2"
    >
      {THEME_OPTIONS.map((option) => {
        const active = preference === option.value
        return (
          <button
            key={option.value}
            type="button"
            onClick={() => setPreference(option.value)}
            aria-pressed={active}
            className={[
              'rounded-control px-2.5 py-1 text-small touch:min-h-12 touch:min-w-12',
              active ? 'bg-surface-1 font-semibold text-text-primary shadow-card' : 'text-text-secondary',
            ].join(' ')}
          >
            {option.label}
          </button>
        )
      })}
    </div>
  )
}

/**
 * Bindet den Ereignisstrom an den Abfrage-Client und den TAN-Dialog (F-UI-07,
 * F-CON-04, F-SYN-04).
 *
 * Der Baustein rendert nichts und haengt sich nur innerhalb des
 * `QueryClientProvider` in den Lebenszyklus ein; so wird der Strom genau einmal
 * je Anwendung geoeffnet. Jedes entpackte Ereignis erreicht zusaetzlich den
 * app-weiten TAN-Provider ({@link TanPromptProvider}), damit `sync.tan_required`
 * den Dialog in jeder Sitzung oeffnet - ueber **dieselbe** Ereignisverbindung
 * (keine zweite `EventSource`).
 */
function ServerEventsBridge() {
  const { onServerEvent } = useTanPrompt()
  useServerEvents(EVENTS_URL, onServerEvent)
  return null
}

/**
 * Wurzel-Provider der Anwendung: Abfrage-Client, Theme, app-weiter Toast und die
 * app-weite TAN-Abfrage (D6, F-UI-02/04/07, F-DES-08, F-SYN-04).
 *
 * Der `ToastProvider` liegt app-weit (Improve-Eintrag T-130), damit Hinweise aus
 * allen Bereichen in derselben Spalte erscheinen statt in mehreren unabhaengigen
 * Spalten. Der `TanPromptProvider` und der `TanDialog` liegen darin, weil die
 * TAN-Abfrage Hinweise meldet und den Job liest; so erscheint sie in jeder
 * Sitzung (F-SYN-04).
 */
export function Providers({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ToastProvider>
          <TanPromptProvider>
            <ServerEventsBridge />
            {children}
            <TanDialog />
          </TanPromptProvider>
        </ToastProvider>
      </ThemeProvider>
    </QueryClientProvider>
  )
}
