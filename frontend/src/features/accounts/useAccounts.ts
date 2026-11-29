/**
 * Datenabfragen der Kontenliste (F-KTO-01/02/03, F-UI-04).
 *
 * TanStack Query mit den zentralen Query-Keys aus `api/keys.ts`: `useAccounts`
 * laedt die Kontenliste samt Gesamtsaldo (`GET /api/accounts`, F-KTO-01/02),
 * `useGroups` die Gruppen mit Kontenzahl und Summe (`GET /api/groups`,
 * F-KTO-03). Beide Abfragen werden spaeter von der SSE-Anbindung (F-UI-07,
 * T-126) ueber ihre Wurzel-Keys neu geladen. Es werden nur die eigenen
 * API-Typen verwendet (keine fremden Server, F-DES-09/Review-Checkliste).
 */

import { useQuery } from '@tanstack/react-query'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { AccountListResponse, GroupListResponse } from '../../api/types'

/** Kontenliste mit Gesamtsaldo (F-KTO-01/02). */
export function useAccounts() {
  return useQuery({
    queryKey: queryKeys.accounts.list(),
    queryFn: ({ signal }) => apiGet<AccountListResponse>('/api/accounts', { signal }),
  })
}

/** Gruppen mit Mitgliedern, Kontenzahl und Summe (F-KTO-03). */
export function useGroups() {
  return useQuery({
    queryKey: queryKeys.groups.list(),
    queryFn: ({ signal }) => apiGet<GroupListResponse>('/api/groups', { signal }),
  })
}
