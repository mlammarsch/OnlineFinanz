import { useEffect, useState } from 'react'

/**
 * Touch-Erkennung nach Eingabegeraet (F-MOB-01, F-MOB-09).
 *
 * Massgeblich ist `pointer: coarse`, nicht die Bildschirmbreite. Der Hook ist
 * reaktiv: wechselt das Eingabegeraet (etwa eine angeschlossene Maus an einem
 * Tablet), folgt der Wert der Medienabfrage. Fehlt `window`/`matchMedia`
 * (Vitest, alte Umgebung), gilt `false` (Maus und Tastatur).
 */
export const TOUCH_MEDIA_QUERY = '(pointer: coarse)'

/** Liest den aktuellen Touch-Zustand; `false`, wenn nicht abfragbar. */
function readIsTouch(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false
  }
  return window.matchMedia(TOUCH_MEDIA_QUERY).matches
}

/** Ob das primaere Eingabegeraet grob zeigt (Touch) statt fein (Maus) (F-MOB-01). */
export function useIsTouch(): boolean {
  const [isTouch, setIsTouch] = useState(readIsTouch)

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return
    }
    const media = window.matchMedia(TOUCH_MEDIA_QUERY)
    const listener = (event: MediaQueryListEvent): void => setIsTouch(event.matches)
    media.addEventListener('change', listener)
    return () => media.removeEventListener('change', listener)
  }, [])

  return isTouch
}
