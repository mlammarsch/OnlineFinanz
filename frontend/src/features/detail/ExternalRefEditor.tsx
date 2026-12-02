/**
 * Editor der externen Referenz (F-ABS-05, F-CON-02).
 *
 * Die externe Referenz (Freitext, z. B. die Transaktions-ID in Actual Budget)
 * wird **ersetzt** und mit der zu Beginn der Bearbeitung bekannten Version
 * gespeichert (optimistisches Sperren, F-CON-02). Ein leerer Entwurf loescht die
 * Referenz (`PUT .../external-ref` mit `value: null`). Bei einem 409 oeffnet der
 * {@link ConflictDialog} mit eigenem und aktuellem Stand; "Meinen Stand
 * uebernehmen" sendet erneut mit der aktuellen Version, "Aktuellen Stand
 * behalten" verwirft die Eingabe (Loesung des M5-Toast-Verhaltens). Der Server
 * begrenzt die Laenge auf 255 Zeichen. Nur Design-Tokens (F-DES-09),
 * Trefferflaechen ueber die Basiskomponenten (F-MOB-02).
 */

import { useRef, useState } from 'react'

import { Button } from '../../components/ui/Button'
import { ConflictDialog } from '../../components/ui/ConflictDialog'
import { focusRing } from '../../components/ui/focusRing'
import { conflictDetail, useSetExternalRef } from '../transactions/mutations'

//: Laenge der Spalte ``transaction.external_ref`` (F-ABS-05).
const MAX_LENGTH = 255

export interface ExternalRefEditorProps {
  transactionId: number
  /** Aktuell gespeicherte externe Referenz (Server-Stand). */
  externalRef: string | null
  /** Bekannte Version der Buchung fuer die Versionspruefung (F-CON-02). */
  version: number
}

/** Offener Konflikt eines Referenz-Setzens (F-CON-02). */
interface RefConflict {
  mine: string
  current: string
  version: number
}

/** Externe Referenz bearbeiten und speichern (F-ABS-05, F-CON-02). */
export function ExternalRefEditor({ transactionId, externalRef, version }: ExternalRefEditorProps) {
  const [draft, setDraft] = useState(externalRef ?? '')
  const [conflict, setConflict] = useState<RefConflict | null>(null)
  //: Version beim Beginn der Bearbeitung (F-CON-02).
  const startVersion = useRef(version)
  //: True, solange der Entwurf seit dem letzten Tastendruck festgehalten wird.
  const pinned = useRef(false)

  const setRef = useSetExternalRef({
    onConflict: (error) => {
      const current = conflictDetail(error)
      if (current === null) {
        return
      }
      setConflict({ mine: draft, current: current.external_ref ?? '', version: current.version })
    },
  })

  const fieldId = `external-ref-${transactionId}`
  const dirty = draft !== (externalRef ?? '')
  const plainError =
    setRef.isError && conflict === null && conflictDetail(setRef.error) === null
      ? setRef.error instanceof Error
        ? setRef.error.message
        : 'Die externe Referenz konnte nicht gespeichert werden.'
      : null

  const change = (value: string): void => {
    if (!pinned.current) {
      pinned.current = true
      startVersion.current = version
    }
    setDraft(value)
  }

  const save = (): void => {
    const value = draft.trim() === '' ? null : draft
    setRef.mutate(
      { id: transactionId, value, version: startVersion.current },
      { onSuccess: () => { pinned.current = false } },
    )
  }

  const takeMine = (): void => {
    if (conflict === null) {
      return
    }
    pinned.current = false
    const value = conflict.mine.trim() === '' ? null : conflict.mine
    setRef.mutate(
      { id: transactionId, value, version: conflict.version },
      { onSuccess: () => { pinned.current = false } },
    )
    setConflict(null)
  }

  const keepCurrent = (): void => {
    if (conflict === null) {
      return
    }
    pinned.current = false
    setDraft(conflict.current)
    setConflict(null)
  }

  return (
    <>
      <form
        className="flex flex-col gap-2"
        onSubmit={(event) => {
          event.preventDefault()
          save()
        }}
      >
        <div className="flex items-baseline justify-between gap-2">
          <label htmlFor={fieldId} className="text-small font-semibold text-text-secondary">
            Externe Referenz
          </label>
          {dirty ? <span className="text-small text-text-secondary">ungespeichert</span> : null}
        </div>
        <input
          id={fieldId}
          type="text"
          value={draft}
          maxLength={MAX_LENGTH}
          autoComplete="off"
          onChange={(event) => change(event.target.value)}
          className={`min-h-10 w-full rounded-control border border-line bg-surface-1 px-3 text-input text-text-primary touch:min-h-12 ${focusRing}`}
        />
        <div className="flex justify-end">
          <Button type="submit" variant="secondary" disabled={setRef.isPending}>
            Referenz speichern
          </Button>
        </div>
        {plainError === null ? null : (
          <p role="alert" className="text-small text-error">
            {plainError}
          </p>
        )}
      </form>
      <ConflictDialog
        open={conflict !== null}
        onOpenChange={(open) => {
          if (!open) {
            setConflict(null)
          }
        }}
        fields={
          conflict === null
            ? []
            : [
                {
                  key: 'external_ref',
                  label: 'Externe Referenz',
                  mine: conflict.mine,
                  current: conflict.current,
                },
              ]
        }
        onTakeMine={takeMine}
        onKeepCurrent={keepCurrent}
      />
    </>
  )
}
