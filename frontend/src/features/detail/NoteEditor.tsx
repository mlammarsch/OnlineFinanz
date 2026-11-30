/**
 * Notiz-Editor der Einzelbuchung (F-DET-01, F-ABS-05, F-CON-01/02).
 *
 * Zwei Aktionen:
 *
 * - **Ersetzen** (F-CON-02): sendet den Entwurf mit der zu Beginn der Bearbeitung
 *   bekannten Version (optimistisches Sperren). Antwortet der Server 409, oeffnet
 *   der {@link ConflictDialog} mit eigenem und aktuellem Stand; "Meinen Stand
 *   uebernehmen" sendet erneut mit der **aktuellen** Version, "Aktuellen Stand
 *   behalten" verwirft die Eingabe (Loesung des M5-Toast-Verhaltens).
 * - **Anhaengen** (F-CON-01): atomar und ohne Version; der Server ergaenzt den
 *   Text und liefert den neuen Notizstand zurueck.
 *
 * Der Entwurf liegt im eigenen Zustand dieser Komponente; der Aufrufer setzt
 * `key` auf die Buchungs-ID, ein Wechsel der Buchung setzt ihn zurueck. Die
 * Version fuer das Ersetzen wird beim ersten Tastendruck festgehalten, damit ein
 * zwischenzeitlicher Fremdstand (auch ueber SSE, F-UI-07) nicht unbemerkt
 * ueberschrieben wird. Nur Design-Tokens (F-DES-09), Trefferflaechen ueber die
 * Basiskomponenten (F-MOB-02).
 */

import { useRef, useState } from 'react'

import { Button } from '../../components/ui/Button'
import { ConflictDialog } from '../../components/ui/ConflictDialog'
import { focusRing } from '../../components/ui/focusRing'
import { conflictDetail, useAppendNote, useSetNote } from '../transactions/mutations'

export interface NoteEditorProps {
  transactionId: number
  /** Aktuell gespeicherte Notiz (Server-Stand). */
  note: string | null
  /** Bekannte Version der Buchung fuer die Versionspruefung (F-CON-02). */
  version: number
}

/** Offener Konflikt eines Notiz-Ersetzens (F-CON-02). */
interface NoteConflict {
  mine: string
  current: string
  version: number
}

/** Notiz bearbeiten, ersetzen und anhaengen (F-DET-01, F-ABS-05, F-CON-01/02). */
export function NoteEditor({ transactionId, note, version }: NoteEditorProps) {
  const [draft, setDraft] = useState(note ?? '')
  const [conflict, setConflict] = useState<NoteConflict | null>(null)
  //: Version beim Beginn der Bearbeitung (F-CON-02).
  const startVersion = useRef(version)
  //: True, solange der Entwurf seit dem letzten Tastendruck festgehalten wird.
  const pinned = useRef(false)

  const setNote = useSetNote({
    onConflict: (error) => {
      const current = conflictDetail(error)
      if (current === null) {
        return
      }
      setConflict({ mine: draft, current: current.note ?? '', version: current.version })
    },
  })
  const appendNote = useAppendNote()

  const fieldId = `note-${transactionId}`
  const dirty = draft !== (note ?? '')
  const appendText = draft.trim()
  const plainError =
    setNote.isError && conflict === null && conflictDetail(setNote.error) === null
      ? setNote.error instanceof Error
        ? setNote.error.message
        : 'Die Notiz konnte nicht gespeichert werden.'
      : null

  const change = (value: string): void => {
    if (!pinned.current) {
      pinned.current = true
      startVersion.current = version
    }
    setDraft(value)
  }

  const save = (): void => {
    setNote.mutate(
      { id: transactionId, text: draft, version: startVersion.current },
      { onSuccess: () => { pinned.current = false } },
    )
  }

  const append = (): void => {
    if (appendText === '') {
      return
    }
    appendNote.mutate(
      { id: transactionId, text: draft },
      {
        onSuccess: (detail) => {
          pinned.current = false
          setDraft(detail.note ?? '')
        },
      },
    )
  }

  const takeMine = (): void => {
    if (conflict === null) {
      return
    }
    pinned.current = false
    setNote.mutate(
      { id: transactionId, text: conflict.mine, version: conflict.version },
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
            Notiz
          </label>
          {dirty ? <span className="text-small text-text-secondary">ungespeichert</span> : null}
        </div>
        <textarea
          id={fieldId}
          value={draft}
          rows={3}
          onChange={(event) => change(event.target.value)}
          className={`min-h-20 w-full resize-y rounded-control border border-line bg-surface-1 p-3 text-input text-text-primary ${focusRing}`}
        />
        <div className="flex flex-wrap justify-end gap-2">
          <Button type="button" variant="ghost" disabled={appendText === '' || appendNote.isPending} onClick={append}>
            Notiz anhaengen
          </Button>
          <Button type="submit" variant="secondary" disabled={setNote.isPending}>
            Notiz speichern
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
            : [{ key: 'note', label: 'Notiz', mine: conflict.mine, current: conflict.current }]
        }
        onTakeMine={takeMine}
        onKeepCurrent={keepCurrent}
      />
    </>
  )
}
