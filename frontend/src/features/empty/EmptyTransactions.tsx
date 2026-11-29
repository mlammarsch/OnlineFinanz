/**
 * Leerzustand "keine Buchungen" in der Buchungsliste (F-UI-06, T-136).
 *
 * Erscheint, wenn ein Konto oder eine Gruppe im gewaehlten Zeitraum keine
 * Buchungen hat (`TransactionList` bindet die Komponente bei leerer Liste ein).
 * Erklaerung und naechster sinnvoller Schritt sind reiner Text: Die Aktionen
 * "Jetzt synchronisieren" bzw. "Datei importieren" folgen mit M6, deshalb gibt
 * es hier bewusst keine Schaltflaechen (keine toten Knoepfe, F-UI-06).
 *
 * Der Bereich ergibt sich aus der Route (`/konten/:accountId` bzw.
 * `/gruppen/:groupId`); fuer eine Gruppe ohne Konten zeigt die Komponente den
 * passenden Hinweis, sonst den allgemeinen "keine Buchungen"-Hinweis. Nur
 * Design-Tokens (F-DES-09), Symbol aus Lucide (F-DES-07), UI-Texte Deutsch.
 */

import { useQuery } from '@tanstack/react-query'
import { Inbox } from 'lucide-react'
import { useParams } from 'react-router'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { GroupListResponse } from '../../api/types'

interface EmptyStateText {
  heading: string
  explanation: string
  /** Naechster sinnvoller Schritt als Hinweis (in M5 reiner Text). */
  hint: string
}

/**
 * Text des Leerzustands je Bereich (F-UI-06).
 *
 * Reine Funktion (gleiche Eingabe -> gleiche Ausgabe) und damit unabhaengig von
 * React: Ein Konto ohne Buchungen nennt Sync/Import als naechsten Schritt, eine
 * Gruppe ohne Konten den fehlenden Kontenbezug, eine Gruppe mit Konten aber
 * ohne Buchungen den leeren Zeitraum.
 */
function emptyStateText(isGroup: boolean, groupAccountCount: number | null): EmptyStateText {
  if (!isGroup) {
    return {
      heading: 'Noch keine Buchungen',
      explanation: 'Fuer dieses Konto liegen noch keine Buchungen vor.',
      hint: 'Sobald das Konto synchronisiert oder eine Datei importiert wird, erscheinen die Buchungen hier.',
    }
  }
  if (groupAccountCount === 0) {
    return {
      heading: 'Diese Gruppe enthaelt noch keine Konten',
      explanation: 'In dieser Gruppe sind noch keine Konten zusammengefasst.',
      hint: 'Ordne der Gruppe Konten zu, dann erscheinen deren Buchungen hier.',
    }
  }
  return {
    heading: 'Noch keine Buchungen',
    explanation: 'In dieser Gruppe liegen noch keine Buchungen vor.',
    hint: 'Sobald die Konten der Gruppe synchronisiert oder Dateien importiert werden, erscheinen die Buchungen hier.',
  }
}

export function EmptyTransactions() {
  const { groupId } = useParams()
  const isGroup = groupId !== undefined

  // Kontenzahl der Gruppe fuer den Hinweis "Gruppe ohne Konten" (F-UI-06);
  // nur im Gruppenfall geladen.
  const groupsQuery = useQuery({
    queryKey: queryKeys.groups.list(),
    queryFn: ({ signal }) => apiGet<GroupListResponse>('/api/groups', { signal }),
    enabled: isGroup,
  })

  const groupAccountCount =
    isGroup && groupsQuery.data !== undefined
      ? (groupsQuery.data.items.find((group) => String(group.id) === groupId)?.account_count ?? null)
      : null

  const { heading, explanation, hint } = emptyStateText(isGroup, groupAccountCount)

  return (
    <section
      data-testid="empty-transactions"
      aria-label="Leere Buchungsliste"
      className="flex flex-col items-center gap-2 p-6 text-center"
    >
      <span
        aria-hidden="true"
        className="flex size-12 items-center justify-center rounded-pill bg-surface-2 text-text-secondary"
      >
        <Inbox className="size-6" />
      </span>
      <h2 className="text-body font-semibold text-text-primary">{heading}</h2>
      <p className="text-body text-text-secondary">{explanation}</p>
      <p data-testid="empty-hint" className="text-small text-text-secondary">
        {hint}
      </p>
    </section>
  )
}
