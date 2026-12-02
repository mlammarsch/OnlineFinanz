/**
 * Schritt "Vorschau" des Import-Assistenten (T-158; F-IMP-06/07).
 *
 * Laedt ``POST /api/import/preview`` und zeigt je Zeile den Status
 * neu / bereits vorhanden / Verdachtsdublette samt Zaehlern (F-IMP-06). Die
 * Liste laesst sich nach Status filtern und wird bei grossen Dateien nur im
 * sichtbaren Fenster gerendert (``@tanstack/react-virtual``, F-BUC-06-Analogie).
 * Verdachtsdubletten sind ausschliesslich ein Hinweis; die Aufloesung folgt mit
 * der Dublettenpruefung (M7).
 *
 * Die Wiederherstellungsoption (F-IMP-07) erscheint nur, wenn die Datei Notiz,
 * Kennzeichen (geprueft/abgestimmt) oder externe Referenz traegt, und ist
 * standardmaessig aus. Nur Design-Tokens (F-DES-09), Symbole nur Lucide
 * (F-DES-07), UI-Texte Deutsch, keine fremden Anfragen.
 */

import { useVirtualizer } from '@tanstack/react-virtual'
import { AlertCircle, RefreshCw } from 'lucide-react'
import { useMemo, useRef, useState } from 'react'

import { Button } from '../../components/ui/Button'
import { focusRing } from '../../components/ui/focusRing'
import type { ImportPreviewResponse, ImportPreviewRow } from '../../api/types'

/** Deutsche Beschriftung je Vorschau-Status (F-IMP-06). */
const STATUS_LABELS: Record<string, string> = {
  neu: 'Neu',
  vorhanden: 'Bereits vorhanden',
  verdachtsdublette: 'Verdachtsdublette',
}

/** Filterwerte der Vorschau; ``alle`` zeigt jede Zeile. */
type PreviewFilter = 'alle' | 'neu' | 'vorhanden' | 'verdachtsdublette'

const FILTERS: ReadonlyArray<{ value: PreviewFilter; label: string }> = [
  { value: 'alle', label: 'Alle' },
  { value: 'neu', label: 'Neu' },
  { value: 'vorhanden', label: 'Bereits vorhanden' },
  { value: 'verdachtsdublette', label: 'Verdachtsdubletten' },
]

/** Feste Zeilenhoehe der virtualisierten Liste in Pixeln. */
const ROW_HEIGHT = 40

/** Ab dieser Zeilenzahl greift die Virtualisierung (grosse Dateien, F-IMP-06). */
const VIRTUAL_THRESHOLD = 40

/** Deutsche Beschriftung eines Status; unbekannte Werte bleiben sichtbar. */
function statusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status
}

/** Formatiert einen Betrag in Cent als deutschen Waehrungsstring (F-UI-04). */
function formatAmount(cents: number, currency: string): string {
  try {
    return new Intl.NumberFormat('de-DE', { style: 'currency', currency }).format(cents / 100)
  } catch {
    return `${(cents / 100).toFixed(2)} ${currency}`
  }
}

/** Formatiert ein ISO-Datum (JJJJ-MM-TT) als TT.MM.JJJJ (F-UI-04). */
function formatDate(iso: string): string {
  const parts = iso.split('-')
  if (parts.length !== 3) {
    return iso
  }
  return `${parts[2]}.${parts[1]}.${parts[0]}`
}

export interface StepPreviewProps {
  /** Vorschau je Zeile; ``null`` vor dem Laden (F-IMP-06). */
  preview: ImportPreviewResponse | null
  /** True, waehrend die Vorschau geholt wird. */
  busy: boolean
  /** Klartext eines Vorschaufehlers. */
  error: string | null
  /** True, wenn der Upload-Token abgelaufen ist (F-IMP-01). */
  expired: boolean
  /** True, wenn die Datei wiederherstellbare Werte traegt (F-IMP-07). */
  restoreAvailable: boolean
  /** Wiederherstellung auch fuer bereits vorhandene Buchungen (Standard aus). */
  restoreExisting: boolean
  onRestoreChange: (value: boolean) => void
  /** Laedt die Vorschau erneut. */
  onReload: () => void
  /** Beginnt mit einer neuen Datei (abgelaufener Token). */
  onRestart: () => void
}

export function StepPreview({
  preview,
  busy,
  error,
  expired,
  restoreAvailable,
  restoreExisting,
  onRestoreChange,
  onReload,
  onRestart,
}: StepPreviewProps) {
  const [filter, setFilter] = useState<PreviewFilter>('alle')
  const scrollRef = useRef<HTMLDivElement>(null)

  const filtered = useMemo(() => {
    const all: ImportPreviewRow[] = preview?.rows ?? []
    return filter === 'alle' ? all : all.filter((row) => row.status === filter)
  }, [preview, filter])
  const virtualize = filtered.length > VIRTUAL_THRESHOLD

  // `useVirtualizer` liefert Funktionen, die der React-Compiler nicht sicher
  // memoisieren kann (react-hooks/incompatible-library); der Hinweis ist
  // beabsichtigt (gleiches Muster wie TransactionList, T-131).
  // eslint-disable-next-line react-hooks/incompatible-library
  const virtualizer = useVirtualizer({
    count: virtualize ? filtered.length : 0,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => ROW_HEIGHT,
    overscan: 8,
  })
  const virtualItems = virtualizer.getVirtualItems()

  if (expired) {
    return (
      <div data-testid="import-step-preview" className="flex flex-col gap-2">
        <p role="alert" data-testid="import-preview-expired" className="text-body text-error">
          {error ?? 'Der Upload ist abgelaufen oder unbekannt.'}
        </p>
        <Button variant="secondary" data-testid="import-restart" onClick={onRestart} className="touch:w-full">
          Neue Datei waehlen
        </Button>
      </div>
    )
  }

  return (
    <div data-testid="import-step-preview" className="flex flex-col gap-3">
      <p className="text-body text-text-secondary">
        Die Vorschau zeigt je Zeile, ob die Buchung neu ist, bereits vorhanden oder eine Verdachtsdublette.
      </p>

      {busy ? <p data-testid="import-preview-busy" className="text-small text-text-secondary">Die Vorschau wird erstellt ...</p> : null}

      {error !== null && !busy ? (
        <div className="flex flex-col gap-2">
          <p role="alert" data-testid="import-preview-error" className="flex items-center gap-2 text-body text-error">
            <AlertCircle aria-hidden="true" className="size-4 shrink-0" />
            {error}
          </p>
          <Button variant="secondary" data-testid="import-preview-reload" onClick={onReload} className="touch:w-full">
            <RefreshCw aria-hidden="true" className="size-4" />
            Erneut laden
          </Button>
        </div>
      ) : null}

      {preview !== null ? (
        <>
          <div data-testid="import-preview-summary" className="flex flex-wrap gap-3 text-small">
            <span data-testid="import-count-new" className="rounded-pill border border-line bg-surface-2 px-3 py-1">
              Neu: <span className="font-semibold">{preview.summary.neu}</span>
            </span>
            <span
              data-testid="import-count-existing"
              className="rounded-pill border border-line bg-surface-2 px-3 py-1"
            >
              Bereits vorhanden: <span className="font-semibold">{preview.summary.vorhanden}</span>
            </span>
            <span
              data-testid="import-count-suspected"
              className="rounded-pill border border-line bg-surface-2 px-3 py-1"
            >
              Verdachtsdubletten: <span className="font-semibold">{preview.summary.verdachtsdublette}</span>
            </span>
          </div>

          <div role="group" aria-label="Nach Status filtern" className="flex flex-wrap gap-2">
            {FILTERS.map((option) => {
              const active = filter === option.value
              return (
                <button
                  key={option.value}
                  type="button"
                  data-testid={`import-filter-${option.value}`}
                  aria-pressed={active}
                  onClick={() => setFilter(option.value)}
                  className={`rounded-pill border px-3 py-1 text-small ${
                    active
                      ? 'border-accent bg-accent text-on-accent'
                      : 'border-line bg-surface-2 text-text-secondary'
                  } ${focusRing} touch:min-h-12 touch:px-4`}
                >
                  {option.label}
                </button>
              )
            })}
          </div>

          {filtered.length === 0 ? (
            <p data-testid="import-preview-empty" className="text-small text-text-secondary">
              Keine Zeilen in dieser Auswahl.
            </p>
          ) : (
            <div className="flex flex-col rounded-control border border-line">
              <div className="flex shrink-0 gap-3 border-b border-line px-3 py-2 text-small font-semibold text-text-secondary">
                <span className="w-12">Zeile</span>
                <span className="w-24">Datum</span>
                <span className="w-28">Betrag</span>
                <span className="flex-1">Gegenpartei</span>
                <span className="flex-1">Zweck</span>
                <span className="w-32">Status</span>
              </div>
              <div
                ref={scrollRef}
                data-testid="import-preview-virtual"
                className="max-h-72 overflow-y-auto"
              >
                {virtualize ? (
                  <div style={{ height: virtualizer.getTotalSize(), position: 'relative' }}>
                    {virtualItems.map((virtualItem) => {
                      const row = filtered[virtualItem.index]
                      if (row === undefined) {
                        return null
                      }
                      return (
                        <div
                          key={row.row_no}
                          data-testid="import-preview-row"
                          data-status={row.status}
                          style={{
                            position: 'absolute',
                            top: 0,
                            left: 0,
                            width: '100%',
                            height: ROW_HEIGHT,
                            transform: `translateY(${virtualItem.start}px)`,
                          }}
                          className="flex items-center gap-3 border-b border-line px-3 text-small last:border-0"
                        >
                          <PreviewCells row={row} />
                        </div>
                      )
                    })}
                  </div>
                ) : (
                  <ul>
                    {filtered.map((row) => (
                      <li
                        key={row.row_no}
                        data-testid="import-preview-row"
                        data-status={row.status}
                        className="flex items-center gap-3 border-b border-line px-3 py-2 text-small last:border-0"
                      >
                        <PreviewCells row={row} />
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          )}

          {preview.summary.verdachtsdublette > 0 ? (
            <p data-testid="import-suspected-hint" className="text-small text-text-secondary">
              Verdachtsdubletten sind nur ein Hinweis. Die endgueltige Aufloesung folgt mit der Dublettenpruefung.
            </p>
          ) : null}

          {restoreAvailable ? (
            <label
              data-testid="import-restore-option"
              className="flex items-start gap-2 rounded-control border border-line bg-surface-2 p-3 text-small text-text-secondary"
            >
              <input
                type="checkbox"
                data-testid="import-restore-checkbox"
                checked={restoreExisting}
                onChange={(event) => onRestoreChange(event.target.checked)}
                className={focusRing}
              />
              <span>
                Notiz, geprueft, abgestimmt und externe Referenz auch fuer bereits vorhandene Buchungen uebernehmen
                (Wiederherstellung).
              </span>
            </label>
          ) : (
            <p data-testid="import-restore-unavailable" className="text-small text-text-secondary">
              Die Datei traegt keine Notiz, keine Kennzeichen und keine externe Referenz.
            </p>
          )}
        </>
      ) : null}
    </div>
  )
}

/** Zellen einer Vorschauzeile (gemeinsam fuer virtuelle und einfache Liste). */
function PreviewCells({ row }: { row: ImportPreviewRow }) {
  return (
    <>
      <span className="w-12 shrink-0 text-text-secondary">{row.row_no}</span>
      <span className="w-24 shrink-0 text-text-primary">{formatDate(row.booking_date)}</span>
      <span className="w-28 shrink-0 text-text-primary">{formatAmount(row.amount_cents, row.currency)}</span>
      <span className="flex-1 truncate text-text-primary">{row.counterparty ?? '\u2014'}</span>
      <span className="flex-1 truncate text-text-secondary">{row.purpose ?? '\u2014'}</span>
      <span className="w-32 shrink-0 text-text-secondary">{statusLabel(row.status)}</span>
    </>
  )
}

export default StepPreview
