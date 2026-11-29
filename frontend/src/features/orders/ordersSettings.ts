/**
 * Anzeige-Einstellung des Auftrags-Vorschauzeitraums (F-AUF-01).
 *
 * Der Zeitraum (30, 60 oder 90 Tage) ist - wie das Theme (F-UI-02) - eine
 * reine Anzeige-Einstellung im Browser und liegt in `localStorage`. Er wird
 * bewusst nicht am Server gespeichert: der Zeitraum steuert nur die Vorschau
 * der naechsten Ausfuehrungen, nicht die Daten. Die Auswahl bleibt immer im
 * Kopf des Bereichs sichtbar (F-AUF-01, keine Verwechslung mit dem Zeitraum-
 * filter der Buchungsliste F-SUC-04).
 *
 * Die reinen Funktionen kommen ohne DOM aus und lassen sich in Vitest direkt
 * pruefen.
 */

import { useCallback, useState } from 'react'

import type { StandingOrderHorizon } from '../../api/types'

/** Schluessel der Wahl in `localStorage` (F-AUF-01). */
export const ORDERS_HORIZON_STORAGE_KEY = 'finue.orders-horizon'

/** Standard-Zeitraum der Vorschau (F-AUF-01, entspricht dem Server-Default). */
export const ORDERS_HORIZON_DEFAULT: StandingOrderHorizon = 30

/** Waehlbare Zeitraeume in Anzeige-Reihenfolge (F-AUF-01). */
export const ORDERS_HORIZONS: readonly StandingOrderHorizon[] = [30, 60, 90]

/** Prueft, ob ein Wert ein gueltiger Vorschauzeitraum ist (F-AUF-01). */
export function isStandingOrderHorizon(value: unknown): value is StandingOrderHorizon {
  return value === 30 || value === 60 || value === 90
}

/**
 * Wandelt einen gespeicherten Wert in einen Zeitraum um (F-AUF-01).
 *
 * Ohne Treffer, bei ungueltigem Wert oder ohne `localStorage` gilt der
 * Standard (30 Tage). Reine Funktion ohne DOM.
 */
export function parseStoredHorizon(raw: string | null): StandingOrderHorizon {
  if (raw === null) {
    return ORDERS_HORIZON_DEFAULT
  }
  const value = Number(raw)
  return isStandingOrderHorizon(value) ? value : ORDERS_HORIZON_DEFAULT
}

/** Beschriftung eines Zeitraums fuer den Kopf (F-AUF-01). */
export function horizonLabel(horizon: StandingOrderHorizon): string {
  return `naechste ${horizon} Tage`
}

/** Liest die gespeicherte Wahl; ohne Treffer oder ohne `localStorage` 30 (F-AUF-01). */
function readStoredHorizon(): StandingOrderHorizon {
  if (typeof window === 'undefined') {
    return ORDERS_HORIZON_DEFAULT
  }
  try {
    return parseStoredHorizon(window.localStorage.getItem(ORDERS_HORIZON_STORAGE_KEY))
  } catch {
    // Privater Modus oder gesperrter Speicher: der Standard bleibt.
    return ORDERS_HORIZON_DEFAULT
  }
}

export interface UseOrdersHorizon {
  horizon: StandingOrderHorizon
  setHorizon: (horizon: StandingOrderHorizon) => void
}

/**
 * Vorschauzeitraum mit Speicherung im Browser (F-AUF-01).
 *
 * Der Wert ueberlebt einen Neustart; ein Wechsel des Zeitraums loest eine neue
 * Abfrage aus (der Query-Key traegt den Zeitraum).
 */
export function useOrdersHorizon(): UseOrdersHorizon {
  const [horizon, setHorizonState] = useState<StandingOrderHorizon>(readStoredHorizon)

  const setHorizon = useCallback((next: StandingOrderHorizon) => {
    setHorizonState(next)
    try {
      window.localStorage.setItem(ORDERS_HORIZON_STORAGE_KEY, String(next))
    } catch {
      // Speichern nicht moeglich: die Wahl gilt dann nur fuer diese Sitzung.
    }
  }, [])

  return { horizon, setHorizon }
}
