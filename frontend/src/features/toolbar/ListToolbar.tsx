/**
 * Listen-Toolbar der Buchungsansicht (T-147; F-SUC-01/04/07, F-ABS-04).
 *
 * Die Toolbar sitzt unter dem Listenkopf und wirkt auf die Tagesliste von Konto
 * und Gruppe. Sie traegt:
 *
 * - ein Suchfeld (`type=search`, `enterkeyhint=search`) mit Entprellung
 *   (F-SUC-01); das Eingetippte wird verzoegert als `q` in die URL geschrieben,
 * - das Zeitraum-Menue (30/90/365 [Standard]/laufendes Jahr/Vorjahr/frei
 *   von-bis/alle, F-SUC-04) ueber {@link PeriodMenu}; "frei von-bis" blendet
 *   zwei native Datumsfelder ein,
 * - die Zusatzfilter abgestimmt/geprueft (je alle/ja/nein) und "mit Notiz"
 *   (F-SUC-07, F-ABS-04) ueber {@link FilterMenu},
 * - die sichtbare Kennzeichnung der aktiven Filter als Chips mit Entfernen und
 *   die Schaltflaeche "Filter zuruecksetzen",
 * - das "..."-Menue ({@link ToolbarMenu}) mit der Eintragsliste aus der Registry
 *   `menuEntries.ts`.
 *
 * Der Zustand liegt vollstaendig in der URL (`features/view/useViewParams.ts`,
 * T-145): Filterwechsel schreiben einen neuen Verlaufseintrag, der Tippvorgang
 * ersetzt den aktuellen (F-MOB-05). Mehrfeldrige Wechsel (Zeitraum zugleich mit
 * von/bis) schreiben in **einem** Schritt ueber die reinen
 * `parseViewState`/`serializeViewState`-Funktionen, weil die ViewParams nur
 * Einzelfeld-Setzer anbieten - so entsteht beim Umschalten auf "frei von-bis"
 * kein Zwischenzustand ohne Datum (der Server verlangt mindestens eines).
 *
 * Nur Design-Tokens (F-DES-09), Touch-Masse ueber `touch:` (F-MOB-02), keine
 * Funktion nur per Mouseover (F-MOB-09), UI-Texte Deutsch, Symbole nur Lucide.
 */

import { RotateCcw, Search, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router'

import type { TransactionPeriod } from '../../api/types'
import { Button } from '../../components/ui/Button'
import { IconButton } from '../../components/ui/IconButton'
import {
  DEFAULT_VIEW_STATE,
  serializeViewState,
  useViewParams,
  type ViewState,
} from '../view/useViewParams'
import { FilterMenu } from './FilterMenu'
import { PeriodMenu } from './PeriodMenu'
import { ToolbarMenu } from './ToolbarMenu'
import { useToolbarMenuEntries } from './menuEntries'

/** Wartezeit der Sucheingabe bis zum Schreiben in die URL (F-SUC-01). */
export const SEARCH_DEBOUNCE_MS = 250

/** Tage eines Jahres (Standard-Vorschlag des freien Zeitraums). */
const DAYS_PER_YEAR = 365
const MS_PER_DAY = 24 * 60 * 60 * 1000

/** Deutsche Beschriftung je Zeitraum (F-SUC-04). */
const PERIOD_LABELS: Record<TransactionPeriod, string> = {
  '30': 'Letzte 30 Tage',
  '90': 'Letzte 90 Tage',
  '365': 'Letzte 365 Tage',
  current_year: 'Laufendes Jahr',
  previous_year: 'Vorjahr',
  custom: 'Frei von-bis',
  all: 'Alle',
}

/** Formatiert ein Datum als `JJJJ-MM-TT` in lokaler Zeit. */
function isoDate(date: Date): string {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

/** Vorschlag fuer den freien Zeitraum: die letzten 365 Tage (F-SUC-04). */
function defaultCustomRange(): { from: string; to: string } {
  const today = new Date()
  const start = new Date(today.getTime() - DAYS_PER_YEAR * MS_PER_DAY)
  return { from: isoDate(start), to: isoDate(today) }
}

export function ListToolbar() {
  const view = useViewParams()
  const { state } = view
  const [, setSearchParams] = useSearchParams()
  const menuEntries = useToolbarMenuEntries()

  const [text, setText] = useState(state.q)
  const lastWritten = useRef(state.q)
  const setQueryRef = useRef(view.setQuery)

  useEffect(() => {
    setQueryRef.current = view.setQuery
  }, [view.setQuery])

  // Externe Aenderung des Suchbegriffs (Deep-Link, Zurueck, Chip) ins Feld spiegeln.
  useEffect(() => {
    if (state.q !== lastWritten.current) {
      lastWritten.current = state.q
      setText(state.q)
    }
  }, [state.q])

  // Entprelltes Schreiben der Suche in die URL (F-SUC-01).
  useEffect(() => {
    if (text === lastWritten.current) {
      return
    }
    const handle = window.setTimeout(() => {
      lastWritten.current = text
      setQueryRef.current(text)
    }, SEARCH_DEBOUNCE_MS)
    return () => window.clearTimeout(handle)
  }, [text])

  /** Schreibt mehrere Felder in einem Schritt als neuen Verlaufseintrag (F-MOB-05). */
  const applyView = (patch: Partial<ViewState>) => {
    setSearchParams(new URLSearchParams(serializeViewState({ ...state, ...patch })))
  }

  /** Zeitraumwechsel; "frei von-bis" schreibt zugleich einen gueltigen Bereich. */
  const selectPeriod = (period: TransactionPeriod) => {
    if (period === 'custom') {
      const fallback = defaultCustomRange()
      applyView({ period, from: state.from ?? fallback.from, to: state.to ?? fallback.to })
      return
    }
    applyView({ period, from: null, to: null })
  }

  const setCustomRange = (from: string | null, to: string | null) => {
    applyView({ period: 'custom', from, to })
  }

  const filterCount = [state.checked !== null, state.reconciled !== null, state.with_note].filter(
    Boolean,
  ).length

  const chips: Array<{ key: string; label: string; onRemove: () => void }> = []
  if (state.period !== DEFAULT_VIEW_STATE.period) {
    chips.push({
      key: 'period',
      label: `Zeitraum: ${PERIOD_LABELS[state.period]}`,
      onRemove: () => selectPeriod(DEFAULT_VIEW_STATE.period),
    })
  }
  if (state.checked !== null) {
    chips.push({
      key: 'checked',
      label: state.checked ? 'Geprueft: Ja' : 'Geprueft: Nein',
      onRemove: () => view.setChecked(null),
    })
  }
  if (state.reconciled !== null) {
    chips.push({
      key: 'reconciled',
      label: state.reconciled ? 'Abgestimmt: Ja' : 'Abgestimmt: Nein',
      onRemove: () => view.setReconciled(null),
    })
  }
  if (state.with_note) {
    chips.push({ key: 'with_note', label: 'Nur mit Notiz', onRemove: () => view.setWithNote(false) })
  }
  if (state.q.trim() !== '') {
    chips.push({
      key: 'q',
      label: `Suche: ${state.q.trim()}`,
      onRemove: () => {
        setText('')
        view.setQuery('')
      },
    })
  }

  return (
    <div
      data-testid="list-toolbar"
      className="flex flex-col gap-2 border-b border-line bg-surface-1 px-4 py-3"
    >
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative flex min-w-40 flex-1 items-center">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute left-3 size-4 text-text-secondary"
          />
          <input
            type="search"
            enterKeyHint="search"
            aria-label="Buchungen durchsuchen"
            placeholder="Suchen"
            data-testid="toolbar-search"
            value={text}
            onChange={(event) => setText(event.target.value)}
            className="min-h-10 w-full rounded-control border border-line bg-surface-2 py-2 pl-9 pr-3 text-input text-text-primary placeholder:text-text-secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent touch:min-h-12"
          />
        </div>

        <PeriodMenu period={state.period} onSelect={selectPeriod} />
        <FilterMenu
          reconciled={state.reconciled}
          checked={state.checked}
          withNote={state.with_note}
          activeCount={filterCount}
          onReconciled={view.setReconciled}
          onChecked={view.setChecked}
          onWithNote={view.setWithNote}
        />
        <Button
          variant="ghost"
          data-testid="toolbar-reset"
          onClick={view.resetFilters}
          disabled={chips.length === 0}
        >
          <RotateCcw aria-hidden="true" className="size-4" />
          Filter zuruecksetzen
        </Button>

        <div className="ml-auto">
          <ToolbarMenu entries={menuEntries} />
        </div>
      </div>

      {state.period === 'custom' ? (
        <div data-testid="toolbar-custom-range" className="flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1 text-small text-text-secondary">
            Von
            <input
              type="date"
              data-testid="toolbar-custom-from"
              value={state.from ?? ''}
              onChange={(event) =>
                setCustomRange(event.target.value === '' ? null : event.target.value, state.to)
              }
              className="min-h-10 rounded-control border border-line bg-surface-2 px-3 text-input text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent touch:min-h-12"
            />
          </label>
          <label className="flex flex-col gap-1 text-small text-text-secondary">
            Bis
            <input
              type="date"
              data-testid="toolbar-custom-to"
              value={state.to ?? ''}
              onChange={(event) =>
                setCustomRange(state.from, event.target.value === '' ? null : event.target.value)
              }
              className="min-h-10 rounded-control border border-line bg-surface-2 px-3 text-input text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent touch:min-h-12"
            />
          </label>
        </div>
      ) : null}

      {chips.length > 0 ? (
        <div data-testid="toolbar-active-filters" className="flex flex-wrap items-center gap-2">
          {chips.map((chip) => (
            <span
              key={chip.key}
              data-testid={`filter-chip-${chip.key}`}
              className="inline-flex items-center gap-1 rounded-pill bg-surface-3 pl-3 pr-1 text-small text-text-secondary"
            >
              <span className="max-w-48 truncate">{chip.label}</span>
              <IconButton label={`${chip.label} entfernen`} onClick={chip.onRemove} className="size-6">
                <X aria-hidden="true" className="size-3.5" />
              </IconButton>
            </span>
          ))}
        </div>
      ) : null}

      {filterCount > 0 ? (
        <span data-testid="toolbar-filter-count" className="sr-only">
          {filterCount} Filter aktiv
        </span>
      ) : null}
    </div>
  )
}
