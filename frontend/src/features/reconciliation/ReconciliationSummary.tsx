/**
 * Abstimmungskopf je Konto und Gruppe (F-ABS-03).
 *
 * Zeigt kompakt aufklappbar die Kennzahlen der Abstimmung:
 *
 * - **Abgestimmter Saldo** (Anfangssaldo plus Summe der abgestimmten Buchungen),
 * - **Anzahl und Summe nicht abgestimmter Buchungen**; ein Klick auf diesen
 *   Wert setzt den Filter "nicht abgestimmt" (`reconciled=false`, F-ABS-04) ueber
 *   `useViewParams`,
 * - **Differenz zwischen Banksaldo und abgestimmtem Saldo** (fehlt der
 *   Banksaldo, steht dort "kein Banksaldo"),
 * - bei einer Gruppe die **getrennt ausgewiesenen Fremdwaehrungen** laut API
 *   (`foreign`); sie werden nicht in die Summe der Buchwaehrung addiert
 *   (T-088-Regel, F-KTO-02).
 *
 * Die Werte stammen unveraendert aus der API (`useReconciliation`); eine
 * Aenderung der Buchungen aktualisiert den Kopf per SSE (F-UI-07) ohne
 * Neuladen. Nur Design-Tokens (F-DES-09), deutsche UI-Texte (F-DES-05),
 * Touch-Groessen ueber `touch:` (F-MOB-02).
 */

import { ChevronDown } from 'lucide-react'
import type { ReactNode } from 'react'

import { Amount } from '../../components/ui/Amount'
import { Collapsible } from '../../components/ui/Collapsible'
import { cn, focusRing } from '../../components/ui/focusRing'
import type { TransactionScope } from '../transactions/useTransactionList'
import { useViewParams } from '../view/useViewParams'
import { foreignTotals, unreconciledLabel, useReconciliation } from './useReconciliation'

export interface ReconciliationSummaryProps {
  scope: TransactionScope
}

/** Eine Zeile "Beschriftung + Betrag" in der aufgeklappten Uebersicht. */
function FigureRow({
  label,
  children,
  testId,
}: {
  label: string
  children: ReactNode
  testId?: string
}) {
  return (
    <div className="flex items-center justify-between gap-3">
      <dt className="text-small text-text-secondary">{label}</dt>
      <dd data-testid={testId} className="shrink-0">
        {children}
      </dd>
    </div>
  )
}

export function ReconciliationSummary({ scope }: ReconciliationSummaryProps) {
  const { data } = useReconciliation(scope)
  const { state, setReconciled } = useViewParams()

  if (data === undefined) {
    return null
  }

  const foreign = foreignTotals(data)
  const activeFilter = state.reconciled === false

  return (
    <section data-testid="reconciliation" className="pb-3">
      <Collapsible
        trigger={
          <button
            type="button"
            data-testid="reconciliation-toggle"
            aria-label="Abstimmung aufklappen"
            className={cn(
              'group flex w-full items-center gap-2 rounded-control bg-surface-2 px-3 py-2 text-left',
              'text-body text-text-primary touch:min-h-12',
              focusRing,
            )}
          >
            <span className="font-semibold">Abstimmung</span>
            <span className="text-small text-text-secondary">
              {unreconciledLabel(data.unreconciled_count)} offen
            </span>
            <ChevronDown
              aria-hidden="true"
              className="ml-auto size-4 shrink-0 text-text-secondary transition-transform group-data-[state=open]:rotate-180"
            />
          </button>
        }
        contentClassName="pt-2"
      >
        <dl className="flex flex-col gap-2 px-1 text-body">
          <FigureRow label="Abgestimmter Saldo" testId="reconciliation-reconciled-balance">
            <Amount cents={data.reconciled_balance_cents} currency={data.currency} />
          </FigureRow>

          <div className="flex items-center justify-between gap-3">
            <dt className="text-small text-text-secondary">Nicht abgestimmt</dt>
            <dd className="shrink-0">
              <button
                type="button"
                data-testid="reconciliation-unreconciled"
                aria-pressed={activeFilter}
                aria-label="Nur nicht abgestimmte Buchungen zeigen"
                onClick={() => setReconciled(false)}
                className={cn(
                  'flex items-center gap-3 rounded-control px-2 py-1 touch:min-h-12',
                  activeFilter ? 'bg-surface-3' : 'bg-transparent hover:bg-surface-2',
                  focusRing,
                )}
              >
                <span data-testid="reconciliation-unreconciled-count" className="text-small text-text-secondary">
                  {unreconciledLabel(data.unreconciled_count)}
                </span>
                <span data-testid="reconciliation-unreconciled-sum">
                  <Amount cents={data.unreconciled_sum_cents} currency={data.currency} neutral />
                </span>
              </button>
            </dd>
          </div>

          <FigureRow label="Differenz zum Banksaldo" testId="reconciliation-difference">
            {data.difference_cents === null ? (
              <span className="text-small text-text-secondary">kein Banksaldo</span>
            ) : (
              <Amount cents={data.difference_cents} currency={data.currency} neutral />
            )}
          </FigureRow>
        </dl>

        {foreign.length > 0 ? (
          <div data-testid="reconciliation-foreign" className="mt-2 flex flex-col gap-1 px-1">
            <p className="text-small text-text-secondary">Fremdwaehrung (nicht addiert)</p>
            <ul className="flex flex-col gap-1">
              {foreign.map((bucket) => (
                <li
                  key={bucket.currency}
                  data-testid="reconciliation-foreign-row"
                  data-currency={bucket.currency}
                  className="flex items-center justify-between gap-3"
                >
                  <span className="text-small text-text-secondary">{bucket.currency}</span>
                  <Amount cents={bucket.reconciled_balance_cents} currency={bucket.currency} neutral />
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </Collapsible>
    </section>
  )
}
