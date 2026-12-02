/* eslint-disable react-refresh/only-export-components --
 * Bewusst unterdrueckt: Diese Datei traegt neben dem Konfliktdialog die reine
 * Funktion `diffFields` (F-CON-02), damit Vitest sie ohne DOM pruefen kann -
 * dasselbe Muster wie components/ui/BottomSheet.tsx (F-MOB-06). */
import type { ReactNode } from 'react'

import { Button } from './Button'
import { Dialog, DialogClose } from './Dialog'

/**
 * Konfliktdialog mit beiden Staenden (F-CON-02).
 *
 * Erscheint, wenn ein Schreibversuch mit einer veralteten Version abgelehnt
 * wurde (HTTP 409): Der Server hat den Datensatz zwischenzeitlich geaendert.
 * Der Dialog erklaert das ("Wurde zwischenzeitlich auf einem anderen Geraet
 * geaendert.") und zeigt je abweichendem Feld den eigenen Stand ("Ihr Stand")
 * und den aktuellen Serverstand ("Aktueller Stand") nebeneinander; im
 * Touch-Modus stehen sie untereinander (F-MOB-02). Der Nutzer waehlt:
 *
 * - **"Meinen Stand uebernehmen"** - die Eingabe wird mit der **aktuellen**
 *   Version erneut gesendet (der Aufrufer haelt die neue Version),
 * - **"Aktuellen Stand behalten"** - der Serverstand bleibt.
 *
 * Die Feldliste ist generisch (`ConflictField`); die reine Funktion
 * {@link diffFields} filtert die tatsaechlich abweichenden Felder heraus. Nur
 * Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07).
 */

/** Klartext des Konflikts (F-CON-02); identisch zum Hinweis des Toasts. */
export const CONFLICT_TEXT = 'Wurde zwischenzeitlich auf einem anderen Geraet geaendert.'

/** Ein Feld mit dem eigenen und dem aktuellen Serverstand. */
export interface ConflictField {
  /** Stabiler Schluessel (React-Key), z. B. der Feldname. */
  key: string
  /** Sichtbare Feldbeschriftung. */
  label: string
  /** Der eigene (noch nicht gespeicherte) Stand. */
  mine: string
  /** Der aktuelle Stand des Servers aus der 409-Antwort. */
  current: string
}

/**
 * Reine Funktion: nur die Felder, deren Stand abweicht (F-CON-02).
 *
 * Der Dialog zeigt ausschliesslich die abweichenden Felder; gleiche Staende
 * tragen nichts zur Entscheidung bei. Die Reihenfolge bleibt erhalten.
 */
export function diffFields(fields: readonly ConflictField[]): ConflictField[] {
  return fields.filter((field) => field.mine !== field.current)
}

/** Anzeige fuer einen leeren Wert (F-DES-05: neutraler Gedankenstrich). */
const DASH = '\u2014'

/** Ein Stand (eigener oder aktueller) mit Beschriftung. */
function State({ name, value }: { name: string; value: string }) {
  return (
    <div className="flex min-w-0 flex-col gap-1">
      <span className="text-small text-text-secondary">{name}</span>
      <span className="text-body break-words whitespace-pre-wrap text-text-primary">{value === '' ? DASH : value}</span>
    </div>
  )
}

export interface ConflictDialogProps {
  /** Ausloeser; ohne ihn wird der Dialog gesteuert geoeffnet. */
  trigger?: ReactNode
  /** Steuerung von aussen; ohne Angabe verwaltet der Dialog den Zustand selbst. */
  open?: boolean
  onOpenChange?: (open: boolean) => void
  /** Alle Felder des Datensatzes; gezeigt werden nur die abweichenden. */
  fields: readonly ConflictField[]
  /** "Meinen Stand uebernehmen": erneut mit der aktuellen Version senden. */
  onTakeMine: () => void
  /** "Aktuellen Stand behalten": Serverstand uebernehmen. */
  onKeepCurrent: () => void
  className?: string
}

export function ConflictDialog({
  trigger,
  open,
  onOpenChange,
  fields,
  onTakeMine,
  onKeepCurrent,
  className,
}: ConflictDialogProps) {
  const changed = diffFields(fields)

  return (
    <Dialog
      trigger={trigger}
      open={open}
      onOpenChange={onOpenChange}
      title="Konflikt"
      className={className}
      footer={
        <>
          <DialogClose>
            <Button
              variant="secondary"
              className="touch:w-full"
              onClick={() => {
                onKeepCurrent()
              }}
            >
              Aktuellen Stand behalten
            </Button>
          </DialogClose>
          <DialogClose>
            <Button
              className="touch:w-full"
              onClick={() => {
                onTakeMine()
              }}
            >
              Meinen Stand uebernehmen
            </Button>
          </DialogClose>
        </>
      }
    >
      <div className="flex flex-col gap-3">
        <p role="alert" className="text-body text-error">
          {CONFLICT_TEXT}
        </p>
        {changed.length === 0 ? (
          <p className="text-body text-text-secondary">Keine abweichenden Felder.</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {changed.map((field) => (
              <li
                key={field.key}
                className="flex flex-col gap-2 rounded-control border border-line bg-surface-2 p-3"
              >
                <span className="text-small font-semibold text-text-secondary">{field.label}</span>
                <div className="grid grid-cols-2 gap-3 touch:grid-cols-1 touch:gap-2">
                  <State name="Ihr Stand" value={field.mine} />
                  <State name="Aktueller Stand" value={field.current} />
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Dialog>
  )
}

export default ConflictDialog
