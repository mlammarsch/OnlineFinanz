/**
 * Zentrale TanStack-Query-Konfiguration (D6, F-UI-04).
 *
 * Die Voreinstellungen halten den Serverabruf sparsam und vorhersehbar:
 * kurze Frischhaltezeit, kein Wiederholen bei 4xx (ein 404/409 wird nicht
 * besser), beschraenktes Wiederholen bei Netz- und Serverfehlern. Der
 * Query-Client wird als eine Instanz geteilt, damit SSE-Ereignisse (F-UI-07)
 * dieselben Abfragen invalidieren koennen.
 */

import { QueryClient } from '@tanstack/react-query'

import { ApiError } from './client'

/** Frischhaltezeit der Abfragen; kuerzer als die SSE-Aktualisierung braucht. */
export const STALE_TIME_MS = 30_000

/** Hoechstzahl der Wiederholungen bei Netz- und Serverfehlern. */
export const MAX_RETRIES = 2

/**
 * Entscheidet, ob eine fehlgeschlagene Abfrage wiederholt wird.
 *
 * Ein `ApiError` mit 4xx ist endgueltig (Ausnahme: 408/429, die gelten als
 * voruebergehend); Netzfehler (Status 0) und 5xx werden bis `MAX_RETRIES`
 * wiederholt.
 */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (failureCount >= MAX_RETRIES) {
    return false
  }
  if (error instanceof ApiError && error.status !== 0) {
    const retryable = error.status === 408 || error.status === 429 || error.status >= 500
    return retryable
  }
  return true
}

/** Erzeugt einen Query-Client mit den Projekteinstellungen (F-UI-04). */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: STALE_TIME_MS,
        retry: shouldRetry,
        refetchOnWindowFocus: true,
      },
      mutations: {
        retry: false,
      },
    },
  })
}

/** Geteilte Query-Client-Instanz der Anwendung. */
export const queryClient = createQueryClient()
