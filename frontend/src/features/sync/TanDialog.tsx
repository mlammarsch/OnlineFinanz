/**
 * App-weiter TAN-Dialog (T-153; F-SYN-04, F-SYN-10, F-MOB-02/12).
 *
 * Zeigt die offene TAN-Abfrage des Syncs in **jeder** Sitzung. Bei
 * ``tan_kind=text`` erscheinen Challenge-Text und ein TAN-Feld
 * (``inputmode=numeric``, ``autocomplete=one-time-code``) mit "Senden"; bei
 * ``tan_kind=app`` steht "In der App bestaetigen" mit Fortschritt. "Abbrechen"
 * beendet den Bankdialog (F-SYN-10). Die Restzeit bis zur 5-Minuten-Frist ist
 * sichtbar (F-SYN-04).
 *
 * Die TAN liegt **nicht** im React-Zustand: das Feld ist unkontrolliert und wird
 * nach dem Absenden geleert; sie erscheint nie in URL, ``localStorage`` oder
 * Query-Cache (N-SEC-02). Grundform und Touch-Vollbild liefert der Dialog-Baustein
 * T-146 ({@link Dialog}); nur Design-Tokens (F-DES-09).
 */

import { useRef } from 'react'
import type { ReactNode } from 'react'

import { Button } from '../../components/ui/Button'
import { Dialog } from '../../components/ui/Dialog'
import { TanPromptContext, formatRemaining, useTanPrompt, useTanPromptController } from './useTanPrompt'

/**
 * Stellt die app-weite TAN-Abfrage bereit (F-SYN-04). Die Logik liegt im
 * Controller (`useTanPrompt.ts`, testbar ohne DOM); hier nur die
 * Context-Provider-Komponente (JSX gehoert in diese `.tsx`-Datei).
 */
export function TanPromptProvider({ children }: { children: ReactNode }) {
  const value = useTanPromptController()
  return <TanPromptContext.Provider value={value}>{children}</TanPromptContext.Provider>
}

export function TanDialog() {
  const { open, challenge, tanKind, approvalPolls, remainingMs, busy, submitTan, cancel } = useTanPrompt()
  const inputRef = useRef<HTMLInputElement>(null)
  const isApp = tanKind === 'app'

  const closeAndCancel = () => {
    if (inputRef.current !== null) {
      // TAN sofort verwerfen, auch wenn der Dialog ueber Escape/X schliesst.
      inputRef.current.value = ''
    }
    cancel()
  }

  const send = () => {
    const value = inputRef.current?.value.trim() ?? ''
    if (value === '') {
      return
    }
    if (inputRef.current !== null) {
      inputRef.current.value = ''
    }
    submitTan(value)
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) {
          closeAndCancel()
        }
      }}
      title={isApp ? 'In der App bestaetigen' : 'TAN erforderlich'}
      description={
        isApp
          ? 'Bestaetigen Sie die Abfrage in Ihrer Banking-App.'
          : 'Geben Sie die TAN ein, die Ihre Bank anfordert.'
      }
      footer={
        <>
          <Button variant="secondary" data-testid="tan-cancel" onClick={closeAndCancel} disabled={busy}>
            Abbrechen
          </Button>
          {isApp ? null : (
            <Button data-testid="tan-submit" onClick={send} disabled={busy}>
              Senden
            </Button>
          )}
        </>
      }
    >
      <div data-testid="tan-dialog" className="flex flex-col gap-3">
        {challenge === null ? (
          <p className="text-body text-text-secondary">Die TAN-Abfrage wird geladen ...</p>
        ) : (
          <p data-testid="tan-challenge" className="text-body text-text-primary">
            {challenge}
          </p>
        )}

        {isApp ? (
          <div className="flex flex-col gap-1">
            <div
              role="progressbar"
              aria-label="Freigabe laeuft"
              aria-valuetext={`${approvalPolls} Abfragen`}
              className="h-1 w-full overflow-hidden rounded-pill bg-surface-3"
            >
              <span className="block h-full w-1/2 rounded-pill bg-accent motion-safe:animate-pulse" />
            </div>
            <p data-testid="tan-approval-progress" className="text-small text-text-secondary">
              Bitte in der Banking-App bestaetigen. Bisher {approvalPolls} Abfrage(n).
            </p>
          </div>
        ) : (
          <label className="flex flex-col gap-1 text-small text-text-secondary">
            TAN
            <input
              ref={inputRef}
              type="text"
              name="tan"
              inputMode="numeric"
              autoComplete="one-time-code"
              spellCheck={false}
              autoFocus
              data-testid="tan-input"
              className="min-h-10 rounded-control border border-line bg-surface-2 px-3 text-input tracking-widest text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent touch:min-h-12"
            />
          </label>
        )}

        <p data-testid="tan-remaining" className="text-small text-text-secondary">
          Restzeit: {formatRemaining(remainingMs)}
        </p>
        {remainingMs <= 0 ? (
          <p role="status" className="text-small text-warning">
            Die Frist von 5 Minuten ist abgelaufen.
          </p>
        ) : null}
      </div>
    </Dialog>
  )
}

export default TanDialog
