/* eslint-disable react-refresh/only-export-components --
 * Bewusst unterdrueckt: Diese Datei traegt neben der Stapel-Komponente die
 * reinen Funktionen der Randwisch-Erkennung (F-MOB-05), damit Vitest sie ohne
 * DOM pruefen kann - dasselbe Muster wie `app/providers.tsx` (T-124) und
 * `components/ui/BottomSheet.tsx` (T-125). */
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { useLocation, useNavigate, useNavigationType } from 'react-router'

import { cn } from '../components/ui/focusRing'

/**
 * Navigation der Einspaltenansicht als Stapel (F-MOB-05, F-MOB-12).
 *
 * Unterhalb der `md`-Grenze (768 px) zeigt die App-Shell genau einen Bereich
 * (Konten -> Buchungen -> Details). Jeder Schritt ist ein eigener
 * Verlaufseintrag aus React Router (`navigate` legt einen Eintrag an), also
 * funktionieren die Zurueck-Schaltflaeche oben links, die Wisch-Geste vom
 * linken Rand und die Zurueck-Taste des Browsers bzw. Geraets (F-MOB-05).
 *
 * Beim Wechsel laesst {@link StackNavigator} den neuen Bereich aus der
 * Bewegungsrichtung einfahren (vorwaerts von rechts, zurueck von links) ueber
 * `@starting-style` und die Bewegungstokens; bei "Bewegung reduzieren" entfaellt
 * der Uebergang (F-DES-08). Nur Design-Tokens (F-DES-09).
 *
 * Auf Tablets und Desktops (`>= 768 px`, zwei oder drei Spalten) bleibt die
 * Huelle unveraendert; die Randwisch-Geste ist kein Ersatz fuer die Maus, die
 * Touch-Groessen der Bereiche gelten weiter ueber die Variante `touch:`
 * (F-MOB-01). Die fixierten Leisten und das Listenende beruecksichtigen die
 * sicheren Bereiche des Geraets (F-MOB-12).
 */

/** Breite, unter der die Shell einspaltig als Stapel laeuft (Tailwind `md` = 768 px). */
export const STACK_MEDIA_QUERY = '(max-width: 767px)'

/** Startzone am linken Rand, in der ein Wisch als Zurueck-Geste gilt (F-MOB-05). */
export const EDGE_SWIPE_START_ZONE_PX = 24

/** Zurueckgelegte Strecke nach rechts, ab der der Wisch ausloest (F-MOB-05). */
export const EDGE_SWIPE_THRESHOLD_PX = 48

/** Ob der Zeiger im linken Randbereich beginnt (reine Funktion, F-MOB-05). */
export function isInEdgeZone(clientX: number, zone: number = EDGE_SWIPE_START_ZONE_PX): boolean {
  return clientX >= 0 && clientX <= zone
}

/**
 * Ob ein Wisch als Zurueck-Geste zaehlt (reine Funktion, F-MOB-05).
 *
 * Der Wisch muss in der Startzone beginnen und nach rechts die Schwelle
 * ueberschreiten; eine Bewegung nach links loest nie aus.
 */
export function shouldNavigateBack(
  startX: number,
  currentX: number,
  zone: number = EDGE_SWIPE_START_ZONE_PX,
  threshold: number = EDGE_SWIPE_THRESHOLD_PX,
): boolean {
  return isInEdgeZone(startX, zone) && currentX - startX >= threshold
}

/** Liest die Einspalten-Lage; `false`, wenn die Medienabfrage fehlt (Vitest). */
function readIsStack(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false
  }
  return window.matchMedia(STACK_MEDIA_QUERY).matches
}

/** Ob die Shell aktuell einspaltig als Stapel laeuft (reaktiv, F-MOB-05). */
export function useIsStackLayout(): boolean {
  const [isStack, setIsStack] = useState(readIsStack)

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return
    }
    const media = window.matchMedia(STACK_MEDIA_QUERY)
    const listener = (event: MediaQueryListEvent): void => setIsStack(event.matches)
    media.addEventListener('change', listener)
    return () => media.removeEventListener('change', listener)
  }, [])

  return isStack
}

/**
 * Wisch vom linken Rand loest die Zurueck-Navigation aus (F-MOB-05).
 *
 * Beobachtet Zeigerereignisse vom Typ `touch` (Maus und Stift loesen nicht aus);
 * beginnt der Wisch in der Startzone und ueberschreitet die Schwelle, geht es
 * ueber `history.back()` im Verlauf zurueck. Nur in der Einspaltenansicht aktiv.
 */
function useEdgeSwipeBack(enabled: boolean): void {
  const navigate = useNavigate()

  useEffect(() => {
    if (!enabled || typeof document === 'undefined') {
      return
    }

    let startX: number | null = null

    const onPointerDown = (event: PointerEvent): void => {
      if (event.pointerType !== 'touch') {
        return
      }
      startX = isInEdgeZone(event.clientX) ? event.clientX : null
    }

    const onPointerMove = (event: PointerEvent): void => {
      if (startX === null) {
        return
      }
      if (shouldNavigateBack(startX, event.clientX)) {
        startX = null
        navigate(-1)
      }
    }

    const reset = (): void => {
      startX = null
    }

    document.addEventListener('pointerdown', onPointerDown)
    document.addEventListener('pointermove', onPointerMove)
    document.addEventListener('pointerup', reset)
    document.addEventListener('pointercancel', reset)
    return () => {
      document.removeEventListener('pointerdown', onPointerDown)
      document.removeEventListener('pointermove', onPointerMove)
      document.removeEventListener('pointerup', reset)
      document.removeEventListener('pointercancel', reset)
    }
  }, [enabled, navigate])
}

/** Bewegungsrichtung eines Stapelschritts (F-MOB-05). */
export type StackDirection = 'forward' | 'back'

/**
 * Richtung des Slide-Uebergangs aus dem Navigationstyp (reine Funktion).
 *
 * Ein Zurueck-Schritt (`POP`, etwa Browser- oder Geraetezurueck) fahert von
 * links ein, jeder Vorwaertsschritt (`PUSH`, auch `REPLACE`) von rechts.
 */
export function stackDirection(navigationType: string): StackDirection {
  return navigationType === 'POP' ? 'back' : 'forward'
}

/** Bewegungsklassen des Stapeluebergangs (150-250 ms, reduced-motion aus). */
const SLIDE_BASE =
  'transition-transform duration-[var(--duration-slow)] ease-[var(--ease-standard)] motion-reduce:transition-none'

export interface StackNavigatorProps {
  children: ReactNode
}

/**
 * Container der Bereiche mit Stapel-Slide (F-MOB-05).
 *
 * Ab 768 px wird der Inhalt wie bisher als Spaltenhuelle gerendert (kein
 * Uebergang). Einspaltig traegt der Container einen an den Verlaufseintrag
 * gebundenen Schluessel, sodass jeder Schritt neu einfahert; die Richtung
 * stammt aus dem Navigationstyp (Zurueck = `POP`). Der erste Verlaufseintrag
 * wird nicht animiert, damit das Laden der Seite nicht als Schritt wirkt.
 */
export function StackNavigator({ children }: StackNavigatorProps) {
  const isStack = useIsStackLayout()
  const location = useLocation()
  const navigationType = useNavigationType()
  useEdgeSwipeBack(isStack)

  // Schluessel des ersten Verlaufseintrags; bewusst nur einmal gelesen (kein
  // Zustand, der den Uebergang steuert - die Klasse kommt je Eintrag neu).
  const [initialKey] = useState(() => location.key)
  const isInitialEntry = location.key === initialKey

  const direction = stackDirection(navigationType)
  const animate = isStack && !isInitialEntry

  return (
    <div
      key={isStack ? location.key : 'stack-static'}
      data-testid="pane-container"
      data-stack={isStack ? 'stack' : 'columns'}
      data-stack-direction={animate ? direction : undefined}
      className={cn(
        'relative flex min-h-0 flex-1 overflow-hidden',
        animate &&
          cn(
            SLIDE_BASE,
            direction === 'back' ? 'starting:-translate-x-full' : 'starting:translate-x-full',
          ),
      )}
    >
      {children}
    </div>
  )
}
