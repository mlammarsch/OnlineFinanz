/**
 * Auswahlleiste "Auswahl (n)" mit Summe und Schliessen-Symbol (F-SEL-01/02).
 *
 * Desktop: dauerhaft sichtbar ueber der Liste (`sticky`). Touch (F-MOB-12):
 * als Leiste am unteren Rand; den Platz nimmt sie als eigenes Flex-Element ein
 * (`routes/TransactionsPane.tsx` ordnet sie im Touch-Modus unter der Liste an),
 * daher verdeckt sie keinen Listeneintrag und traegt unten die sicheren
 * Bereiche (`env(safe-area-inset-bottom)`).
 *
 * Bedienelemente: "Alle" loest die aktuelle Liste ueber
 * `GET /api/search/selection` auf (F-SEL-01); gemeldet der Server `truncated`,
 * erscheint der Hinweis "Auswahl auf n Buchungen begrenzt". Die Summe nennt die
 * Hauptwaehrung, weitere Waehrungen stehen getrennt daneben (Fremdwaehrung,
 * F-SEL-01). Das Schliessen-Symbol leert die Auswahl.
 *
 * Nur Design-Tokens (F-DES-09), Symbole nur Lucide, UI-Texte Deutsch; kein
 * Bedienelement nur per Mouseover (F-MOB-09).
 */

import { X } from 'lucide-react'

import { Amount } from '../../components/ui/Amount'
import { BottomSheet } from '../../components/ui/BottomSheet'
import { Button } from '../../components/ui/Button'
import { IconButton } from '../../components/ui/IconButton'
import { cn } from '../../components/ui/focusRing'
import { useIsTouch } from '../../components/ui/hooks/useIsTouch'
import { BatchActions } from './BatchActions'
import { useSelection } from './useSelection'

export function SelectionBar() {
  const { count, summary, clear, selectAll, isSelectingAll, truncated, error } = useSelection()
  const isTouch = useIsTouch()

  return (
    <div
      data-testid="selection-bar"
      role="region"
      aria-label="Auswahl"
      className={cn(
        'z-20 flex shrink-0 flex-col gap-1 bg-surface-2 px-4 py-2',
        isTouch
          ? 'border-t border-line pb-[max(var(--spacing),env(safe-area-inset-bottom))]'
          : 'sticky top-0 border-b border-line',
      )}
    >
      <div className="flex items-center gap-3">
        <Button
          variant="ghost"
          data-testid="selection-all"
          onClick={selectAll}
          disabled={isSelectingAll}
        >
          Alle
        </Button>

        {count > 0 ? (
          <>
            <span data-testid="selection-count" className="text-body font-semibold text-text-primary">
              Auswahl ({count})
            </span>
            {summary.total !== null ? (
              <span data-testid="selection-sum">
                <Amount cents={summary.total.amountCents} currency={summary.total.currency} />
              </span>
            ) : null}
            {summary.foreign.map((total) => (
              <span
                key={total.currency}
                data-testid="selection-foreign"
                className="flex items-center gap-1 text-small text-text-secondary"
              >
                Fremdwaehrung
                <Amount cents={total.amountCents} currency={total.currency} />
              </span>
            ))}
            <IconButton
              label="Auswahl schliessen"
              data-testid="selection-close"
              className="ml-auto"
              onClick={clear}
            >
              <X aria-hidden="true" className="size-4" />
            </IconButton>
          </>
        ) : (
          <span className="text-small text-text-secondary">Nichts ausgewaehlt</span>
        )}
      </div>

      {/* Touch: die Aktionen aus F-SEL-03 als Bottom-Sheet (F-MOB-06). Am
          Desktop stehen sie im Detailbereich (`SelectionDetail`, F-DET-02). */}
      {count > 0 && isTouch ? (
        <BottomSheet
          title="Aktionen"
          trigger={
            <Button variant="secondary" data-testid="selection-actions" className="touch:w-full">
              Aktionen
            </Button>
          }
        >
          <BatchActions />
        </BottomSheet>
      ) : null}

      {truncated ? (
        <p data-testid="selection-truncated" className="text-small text-text-secondary">
          Auswahl auf {count} Buchungen begrenzt
        </p>
      ) : null}

      {error !== null ? (
        <p role="alert" data-testid="selection-error" className="text-small text-error">
          {error}
        </p>
      ) : null}
    </div>
  )
}
