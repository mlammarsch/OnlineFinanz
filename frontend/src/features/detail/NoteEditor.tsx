/**
 * Notiz-Editor der Einzelbuchung (F-DET-01, F-ABS-05, F-CON-02).
 *
 * Die Notiz wird **ersetzt** und mit der bekannten Version gespeichert
 * (optimistisches Sperren, F-CON-02). Der Entwurf des Nutzers liegt im eigenen
 * Zustand dieser Komponente: laedt die Detailansicht nach einem Konflikt neu,
 * bleibt die Eingabe dadurch erhalten (der Aufrufer setzt `key` auf die
 * Buchungs-ID, ein Wechsel der Buchung setzt den Entwurf zurueck). Bei einem
 * 409 toastet der Aufrufer "Wurde zwischenzeitlich ... geaendert" und laedt den
 * Datensatz neu; der volle Konfliktdialog mit beiden Staenden folgt in M6.
 * Nur Design-Tokens (F-DES-09), Trefferflaechen ueber die Basiskomponenten
 * (F-MOB-02).
 */

import { useState } from 'react'

import { ConflictError } from '../../api/client'
import { Button } from '../../components/ui/Button'
import { focusRing } from '../../components/ui/focusRing'
import { useSetNote } from '../transactions/mutations'

export interface NoteEditorProps {
  transactionId: number
  /** Aktuell gespeicherte Notiz (Server-Stand). */
  note: string | null
  /** Bekannte Version der Buchung fuer die Versionspruefung (F-CON-02). */
  version: number
  /** Meldet einen Versionskonflikt an den Aufrufer (Hinweis-Toast). */
  onConflict: () => void
}

/** Notiz bearbeiten und speichern (F-DET-01, F-ABS-05). */
export function NoteEditor({ transactionId, note, version, onConflict }: NoteEditorProps) {
  const [draft, setDraft] = useState(note ?? '')
  const setNote = useSetNote({ onConflict })

  const fieldId = `note-${transactionId}`
  const dirty = draft !== (note ?? '')
  const plainError =
    setNote.isError && !(setNote.error instanceof ConflictError)
      ? setNote.error instanceof Error
        ? setNote.error.message
        : 'Die Notiz konnte nicht gespeichert werden.'
      : null

  const save = (): void => {
    setNote.mutate({ id: transactionId, text: draft, version })
  }

  return (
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
        onChange={(event) => setDraft(event.target.value)}
        className={`min-h-20 w-full resize-y rounded-control border border-line bg-surface-1 p-3 text-input text-text-primary ${focusRing}`}
      />
      <div className="flex justify-end">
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
  )
}
