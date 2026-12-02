/**
 * Einzelbuchung im Detailbereich (F-DET-01, F-ABS-01/02, F-CON-01/02).
 *
 * Zeigt alle Felder nach F-DET-01: Gegenpartei, IBAN, Betrag gross,
 * Verwendungszweck (aufklappbar, vollstaendig), Buchungstag, Wertstellung,
 * Buchungsart, Quelle mit Import-Lauf, Pruef-Flag, Abstimmungskennzeichen mit
 * Zeitpunkt und Herkunft sowie die externe Referenz. Notiz, externe Referenz und
 * Kennzeichen sind bearbeitbar.
 *
 * Alle Werte stammen aus `GET /api/transactions/{id}`. Die Kennzeichen werden
 * per **Setz-Semantik** gesetzt (F-CON-01); eine vorgemerkte Buchung laesst
 * sich nicht abstimmen und erklaert das an Ort und Stelle. Notiz und externe
 * Referenz tragen die bekannte Version mit (F-CON-02); ein Versionskonflikt
 * oeffnet den Konfliktdialog mit beiden Staenden (T-146) in der Fachkomponente
 * (`NoteEditor`/`ExternalRefEditor`). Nur Design-Tokens (F-DES-09), Symbole nur
 * Lucide (F-DES-07).
 */

import { useQuery } from '@tanstack/react-query'
import { ChevronDown, ChevronRight } from 'lucide-react'
import type { ReactNode } from 'react'
import { useState } from 'react'

import { ApiError, apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { ImportRunRef, TransactionDetail as TransactionDetailData } from '../../api/types'
import { Amount } from '../../components/ui/Amount'
import { Badge } from '../../components/ui/Badge'
import { Card } from '../../components/ui/Card'
import { Checkbox } from '../../components/ui/Checkbox'
import { Collapsible } from '../../components/ui/Collapsible'
import { cn, focusRing } from '../../components/ui/focusRing'
import { Skeleton } from '../../components/ui/Skeleton'
import { useToast } from '../../components/ui/Toast'
import { formatDate, formatDateTime, formatIban } from '../../lib/format'
import { CONFLICT_TOAST_TEXT, useSetChecked, useSetReconciled } from '../transactions/mutations'
import { ExternalRefEditor } from './ExternalRefEditor'
import { NoteEditor } from './NoteEditor'

export interface TransactionDetailProps {
  transactionId: number
}

//: Anzeigetexte der Quelle (`transaction.origin`, F-DUP-01).
const SOURCE_LABELS: Record<string, string> = { fints: 'FinTS', csv: 'CSV', json: 'JSON' }

//: Anzeigetexte der Herkunft eines Kennzeichens (`*_origin`, F-ABS-01).
const ORIGIN_LABELS: Record<string, string> = { ui: 'UI', mcp: 'MCP', import: 'Import' }

//: Anzeigetexte der Buchungsart (Status der Buchung, F-BUC-02).
const STATUS_LABELS: Record<string, string> = { gebucht: 'Gebucht', vorgemerkt: 'Vorgemerkt' }

//: Anzeigetexte der Import-Lauf-Art (`ImportRun.kind`, F-DET-01).
const RUN_KIND_LABELS: Record<string, string> = { sync: 'FinTS-Sync', csv: 'CSV-Import', json: 'JSON-Import' }

const DASH = '\u2014'

/** Status einer vorgemerkten Buchung; sie laesst sich nicht abstimmen (F-ABS-01). */
const PENDING_STATUS = 'vorgemerkt'

/** Anzeige der ID des Erklaerungstextes zur vorgemerkten Buchung (F-ABS-01). */
const PENDING_HINT_ID = 'detail-pending-hint'

function label(map: Record<string, string>, value: string): string {
  return map[value] ?? value
}

function sourceLabel(origin: string): string {
  return label(SOURCE_LABELS, origin)
}

function originLabel(origin: string | null): string {
  return origin === null ? DASH : label(ORIGIN_LABELS, origin)
}

function statusLabel(status: string): string {
  return label(STATUS_LABELS, status)
}

function runLabel(run: ImportRunRef | null): string {
  if (run === null) {
    return DASH
  }
  return `${label(RUN_KIND_LABELS, run.kind)} \u00b7 ${formatDateTime(run.started_at)}`
}

/** Eine Feldzeile mit Beschriftung und Wert. */
function Field({ name, children }: { name: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-small text-text-secondary">{name}</dt>
      <dd className="text-body text-text-primary">{children}</dd>
    </div>
  )
}

/** Platzhalter in Form des spaeteren Inhalts (F-DES-08). */
function DetailSkeleton() {
  return (
    <div className="flex flex-col gap-4 p-4" aria-hidden="true">
      <Skeleton className="h-4 w-24" />
      <Skeleton className="h-8 w-44" />
      <Skeleton className="h-10 w-32" />
      <Skeleton className="h-40 w-full" />
    </div>
  )
}

/** Einzelbuchung im Detailbereich (F-DET-01). */
export function TransactionDetail({ transactionId }: TransactionDetailProps) {
  const { showToast } = useToast()
  const conflict = () => showToast(CONFLICT_TOAST_TEXT, 'error')

  const detail = useQuery({
    queryKey: queryKeys.transactions.detail(transactionId),
    queryFn: ({ signal }) => apiGet<TransactionDetailData>(`/api/transactions/${transactionId}`, { signal }),
  })

  const setChecked = useSetChecked({ onConflict: conflict })
  const setReconciled = useSetReconciled({ onConflict: conflict })

  const [purposeOpen, setPurposeOpen] = useState(false)

  if (detail.status === 'pending') {
    return <DetailSkeleton />
  }

  if (detail.status === 'error') {
    const message =
      detail.error instanceof ApiError ? detail.error.message : 'Die Buchung konnte nicht geladen werden.'
    return (
      <div className="p-4">
        <p role="alert" className="text-body text-error">
          {message}
        </p>
      </div>
    )
  }

  const data = detail.data
  const isPending = data.status === PENDING_STATUS
  const checkedText =
    data.checked && data.checked_at !== null
      ? `Geprueft am ${formatDateTime(data.checked_at)} (${originLabel(data.checked_origin)}).`
      : 'Noch nicht geprueft.'
  const reconciledText =
    data.reconciled && data.reconciled_at !== null
      ? `Abgestimmt am ${formatDateTime(data.reconciled_at)} (${originLabel(data.reconciled_origin)}).`
      : 'Noch nicht abgestimmt.'

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto p-4">
      <header className="flex flex-col gap-2">
        <span className="truncate text-small text-text-secondary">{data.account_name}</span>
        <div className="flex items-start justify-between gap-3">
          <h2 className="min-w-0 flex-1 text-balance font-semibold break-words">
            {data.counterparty ?? 'Unbekannte Gegenpartei'}
          </h2>
          <Badge variant="status" tone={isPending ? 'warning' : 'neutral'}>
            {statusLabel(data.status)}
          </Badge>
        </div>
        <Amount cents={data.amount_cents} currency={data.currency} size="total" />
      </header>

      <Card className="flex flex-col gap-4">
        <dl className="grid grid-cols-2 gap-4">
          <Field name="Buchungsart">{statusLabel(data.status)}</Field>
          <Field name="Quelle">{sourceLabel(data.origin)}</Field>
          <Field name="Buchungstag">{formatDate(data.booking_date)}</Field>
          <Field name="Wertstellung">{data.value_date === null ? DASH : formatDate(data.value_date)}</Field>
          <Field name="Betrag">
            <Amount cents={data.amount_cents} currency={data.currency} />
          </Field>
          <Field name="Gegenpartei">{data.counterparty ?? DASH}</Field>
          <Field name="IBAN">{data.counterparty_iban === null ? DASH : formatIban(data.counterparty_iban)}</Field>
          <Field name="Import-Lauf">{runLabel(data.import_run)}</Field>
        </dl>
      </Card>

      <Card className="flex flex-col gap-2">
        <span className="text-small text-text-secondary">Verwendungszweck</span>
        {data.purpose === null || data.purpose === '' ? (
          <p className="text-body text-text-primary">{DASH}</p>
        ) : (
          <Collapsible
            open={purposeOpen}
            onOpenChange={setPurposeOpen}
            trigger={
              <button
                type="button"
                className={cn(
                  'flex w-full items-center justify-between gap-2 rounded-control px-1 py-1 text-left text-body text-text-primary',
                  'hover:bg-surface-2 touch:min-h-12',
                  focusRing,
                )}
              >
                <span className={cn('min-w-0 flex-1', purposeOpen ? '' : 'truncate')}>{data.purpose}</span>
                {purposeOpen ? (
                  <ChevronDown aria-hidden="true" className="size-4 shrink-0 text-text-secondary" />
                ) : (
                  <ChevronRight aria-hidden="true" className="size-4 shrink-0 text-text-secondary" />
                )}
              </button>
            }
            contentClassName="pt-1"
          >
            <p className="break-words px-1 text-body whitespace-pre-wrap text-text-primary">{data.purpose}</p>
          </Collapsible>
        )}
      </Card>

      <Card className="flex flex-col gap-4">
        <div className="flex flex-col gap-1">
          <Checkbox
            label="Geprueft"
            checked={data.checked}
            disabled={setChecked.isPending}
            onChange={(event) => setChecked.mutate({ id: data.id, value: event.target.checked })}
          >
            Geprueft
          </Checkbox>
          <p className="text-small text-text-secondary">{checkedText}</p>
        </div>
        <div className="flex flex-col gap-1">
          <Checkbox
            label="Abgestimmt"
            checked={data.reconciled}
            disabled={isPending || setReconciled.isPending}
            aria-describedby={isPending ? PENDING_HINT_ID : undefined}
            onChange={(event) => setReconciled.mutate({ id: data.id, value: event.target.checked })}
          >
            Abgestimmt
          </Checkbox>
          {isPending ? (
            <p id={PENDING_HINT_ID} className="text-small text-text-secondary">
              Vorgemerkte Buchungen lassen sich nicht abstimmen.
            </p>
          ) : (
            <p className="text-small text-text-secondary">{reconciledText}</p>
          )}
        </div>
      </Card>

      <Card>
        <ExternalRefEditor
          key={`ref-${data.id}`}
          transactionId={data.id}
          externalRef={data.external_ref}
          version={data.version}
        />
      </Card>

      <Card>
        <NoteEditor
          key={data.id}
          transactionId={data.id}
          note={data.note}
          version={data.version}
        />
      </Card>
    </div>
  )
}

export default TransactionDetail
