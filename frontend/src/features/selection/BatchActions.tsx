/**
 * Aktionen der Mehrfachauswahl (T-154, F-DET-02, F-SEL-03, F-ABS-02, F-CON-03).
 *
 * Buendelt die Batch-Aktionen aus F-SEL-03 auf der aktuellen Auswahl:
 * Notiz setzen oder anhaengen, als geprueft/ungeprueft und als abgestimmt/nicht
 * abgestimmt markieren (ueber `useBatch`), die Auswahl exportieren (Export-Dialog
 * aus T-152 mit Umfang `selection`) und die Auswahl als Markdown in die
 * Zwischenablage kopieren. Nach einem Lauf zeigt die Ergebnisanzeige je Buchung
 * die Zusammenfassung (n geaendert, m unveraendert, k Konflikte, f Fehler) samt
 * Konflikt- und Fehlerliste mit deutschem Klartext; bei Konflikten laesst sich
 * die Aktion auf den aktuellen Stand erneut anwenden (F-CON-03, F-CON-02).
 *
 * Die Komponente wird an zwei Stellen gerendert: im Detailbereich
 * (`SelectionDetail`, Desktop) und in der Auswahlleiste als Bottom-Sheet
 * (Touch, F-MOB-06). Beide Instanzen teilen die Auswahl ueber den Kontext.
 * Nur Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07), UI-Texte Deutsch.
 */

import { ClipboardCopy, Download } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useLocation, useParams } from 'react-router'

import type { ExportRouteContext } from '../export/exportRequest'
import { buildExportRequest } from '../export/exportRequest'
import { ExportDialog } from '../export/ExportDialog'
import { useExport } from '../export/useExport'
import { useViewParams } from '../view/useViewParams'
import { Button } from '../../components/ui/Button'
import { cn } from '../../components/ui/focusRing'
import { useSelection } from './useSelection'
import { useBatch } from './useBatch'
import { batchItemText, batchSummaryText, selectionIds } from './batchResult'

/** Liest eine positive ganzzahlige Routen-ID; sonst `null`. */
function routeId(raw: string | undefined): number | null {
  if (raw === undefined) {
    return null
  }
  const value = Number(raw)
  return Number.isInteger(value) && value >= 1 ? value : null
}

export interface BatchActionsProps {
  className?: string
}

export function BatchActions({ className }: BatchActionsProps) {
  const { entries, count } = useSelection()
  const { busy, summary, error, canRetry, run, retry } = useBatch()
  const { state } = useViewParams()
  const { accountId, groupId } = useParams()
  const location = useLocation()
  const exportState = useExport()

  const [note, setNote] = useState('')
  const [exportOpen, setExportOpen] = useState(false)
  const [fallbackText, setFallbackText] = useState<string | null>(null)

  const ids = useMemo(() => selectionIds(entries), [entries])
  const disabled = busy || count === 0
  const noteIsEmpty = note.trim() === ''

  const accountNumber = routeId(accountId)
  const groupNumber = routeId(groupId)
  const searchView =
    location.pathname === '/suche' ||
    (accountNumber === null &&
      groupNumber === null &&
      (state.q.trim() !== '' || state.sort !== 'date' || state.direction !== 'desc'))
  const route: ExportRouteContext = { accountId: accountNumber, groupId: groupNumber, searchView }

  const markdownRequest = useMemo(
    () =>
      buildExportRequest({
        view: state,
        route,
        format: 'md',
        scope: 'selection',
        transactionIds: ids,
      }),
    // `route` ist ein neues Objekt je Render; die enthaltenen Werte entscheiden.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [state, accountNumber, groupNumber, searchView, ids],
  )

  const handleCopy = async (): Promise<void> => {
    setFallbackText(null)
    const text = await exportState.copyMarkdown(markdownRequest)
    setFallbackText(text)
  }

  return (
    <div data-testid="batch-actions" className={cn('flex flex-col gap-4', className)}>
      <div className="flex flex-col gap-2">
        <label
          htmlFor="batch-note-input"
          className="text-small font-semibold text-text-secondary"
        >
          Notiz
        </label>
        <textarea
          id="batch-note-input"
          data-testid="batch-note-input"
          value={note}
          disabled={disabled}
          rows={2}
          placeholder="Notiztext"
          onChange={(event) => setNote(event.target.value)}
          className="rounded-control border border-line bg-surface-2 px-3 py-2 text-input text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        />
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            data-testid="batch-note-set"
            disabled={disabled}
            className="touch:w-full"
            onClick={() => {
              void run('note_set', note)
            }}
          >
            Notiz setzen
          </Button>
          <Button
            variant="secondary"
            data-testid="batch-note-append"
            disabled={disabled || noteIsEmpty}
            className="touch:w-full"
            onClick={() => {
              void run('note_append', note)
            }}
          >
            Notiz anhaengen
          </Button>
        </div>
      </div>

      <fieldset className="flex flex-col gap-2">
        <legend className="text-small font-semibold text-text-secondary">Kennzeichen</legend>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            data-testid="batch-checked-set"
            disabled={disabled}
            className="touch:w-full"
            onClick={() => {
              void run('checked', true)
            }}
          >
            Als geprueft
          </Button>
          <Button
            variant="secondary"
            data-testid="batch-checked-unset"
            disabled={disabled}
            className="touch:w-full"
            onClick={() => {
              void run('checked', false)
            }}
          >
            Als ungeprueft
          </Button>
          <Button
            variant="secondary"
            data-testid="batch-reconciled-set"
            disabled={disabled}
            className="touch:w-full"
            onClick={() => {
              void run('reconciled', true)
            }}
          >
            Als abgestimmt
          </Button>
          <Button
            variant="secondary"
            data-testid="batch-reconciled-unset"
            disabled={disabled}
            className="touch:w-full"
            onClick={() => {
              void run('reconciled', false)
            }}
          >
            Nicht abgestimmt
          </Button>
        </div>
      </fieldset>

      <div className="flex flex-wrap gap-2 border-t border-line pt-3">
        <Button
          variant="secondary"
          data-testid="batch-export"
          disabled={disabled}
          className="touch:w-full"
          onClick={() => setExportOpen(true)}
        >
          <Download aria-hidden="true" className="size-4" />
          Exportieren
        </Button>
        <Button
          variant="secondary"
          data-testid="batch-copy-md"
          disabled={disabled}
          className="touch:w-full"
          onClick={() => {
            void handleCopy()
          }}
        >
          <ClipboardCopy aria-hidden="true" className="size-4" />
          Als Markdown kopieren
        </Button>
      </div>

      {exportState.message !== null ? (
        <p data-testid="batch-copy-message" className="text-small text-text-secondary">
          {exportState.message}
        </p>
      ) : null}

      {exportState.error !== null ? (
        <p role="alert" data-testid="batch-copy-error" className="text-small text-error">
          {exportState.error}
        </p>
      ) : null}

      {fallbackText !== null ? (
        <label className="flex flex-col gap-1 text-small text-text-secondary">
          Markdown (bitte kopieren)
          <textarea
            data-testid="batch-copy-fallback"
            readOnly
            value={fallbackText}
            className="h-32 rounded-control border border-line bg-surface-2 p-2 font-mono text-small text-text-primary"
          />
        </label>
      ) : null}

      {summary !== null ? (
        <div
          data-testid="batch-result"
          role="status"
          aria-live="polite"
          className="flex flex-col gap-2 rounded-card border border-line bg-surface-2 p-3"
        >
          <p data-testid="batch-result-summary" className="text-body font-semibold text-text-primary">
            {batchSummaryText(summary)}
          </p>

          {summary.conflicts.length > 0 ? (
            <ul data-testid="batch-result-conflicts" className="flex flex-col gap-1">
              {summary.conflicts.map((item) => (
                <li key={`konflikt-${item.id}`} className="text-small text-warning">
                  Buchung {item.id}: {batchItemText('konflikt', item)}
                </li>
              ))}
            </ul>
          ) : null}

          {summary.errors.length > 0 ? (
            <ul data-testid="batch-result-errors" className="flex flex-col gap-1">
              {summary.errors.map((item) => (
                <li key={`fehler-${item.id}`} className="text-small text-error">
                  Buchung {item.id}: {batchItemText('fehler', item)}
                </li>
              ))}
            </ul>
          ) : null}

          {canRetry ? (
            <Button
              variant="secondary"
              data-testid="batch-retry"
              disabled={busy}
              className="touch:w-full"
              onClick={() => {
                void retry()
              }}
            >
              Erneut auf aktuellen Stand anwenden
            </Button>
          ) : null}
        </div>
      ) : null}

      {error !== null ? (
        <p role="alert" data-testid="batch-error" className="text-small text-error">
          {error}
        </p>
      ) : null}

      <ExportDialog
        open={exportOpen}
        onOpenChange={setExportOpen}
        view={state}
        route={route}
        scope="selection"
        transactionIds={ids}
      />
    </div>
  )
}

export default BatchActions
