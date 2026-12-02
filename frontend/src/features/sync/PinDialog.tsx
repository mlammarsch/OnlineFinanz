/**
 * PIN-Dialog des Batch-Syncs (T-151; F-SYN-08, N-SEC-02).
 *
 * Wird geoeffnet, wenn ein Bankzugang mit ``store_pin=false`` und ohne
 * gespeicherte PIN synchronisiert werden soll. Die PIN steht ausschliesslich im
 * lokalen Zustand dieser Komponente, wird nur im Anfragekoerper des Anstosses
 * gesendet und unmittelbar nach dem Absenden geleert - nie in URL,
 * ``localStorage``, Query-Cache oder Log (F-SYN-08, N-SEC-02). Das Eingabefeld
 * ist ``type=password`` mit ``autocomplete=off``. Grundform und Aktionsleiste
 * liefert der Dialog-Baustein (T-146); auf Touch ist er bildschirmfuellend.
 */

import { useState } from 'react'

import { Button } from '../../components/ui/Button'
import { Dialog } from '../../components/ui/Dialog'

export interface PinDialogProps {
  /** True, solange eine PIN abgefragt wird. */
  open: boolean
  /** Anzeigename des Bankzugangs (z. B. der Bankname), ohne Geheimnis. */
  accessName: string
  /** Uebernimmt die eingegebene PIN im Arbeitsspeicher des Aufrufers. */
  onSubmit: (pin: string) => void
  /** Steuerung des Dialogs (Abbrechen/Escape/Schliessen). */
  onOpenChange: (open: boolean) => void
}

export function PinDialog({ open, accessName, onSubmit, onOpenChange }: PinDialogProps) {
  const [pin, setPin] = useState('')

  // Beim Schliessen (Abbrechen/Escape/Schliessen-Schaltflaeche) die PIN sofort
  // verwerfen (N-SEC-02); kein Zustand aus der vorigen Abfrage bleibt stehen.
  const handleOpenChange = (next: boolean) => {
    if (!next) {
      setPin('')
    }
    onOpenChange(next)
  }

  const submit = () => {
    if (pin.trim() === '') {
      return
    }
    const value = pin
    setPin('')
    onSubmit(value)
  }

  return (
    <Dialog
      open={open}
      onOpenChange={handleOpenChange}
      title="PIN eingeben"
      description={`Fuer ${accessName} wird die PIN benoetigt. Sie bleibt nur bis zum Absenden im Speicher.`}
      footer={
        <>
          <Button variant="secondary" onClick={() => handleOpenChange(false)}>
            Abbrechen
          </Button>
          <Button onClick={submit} disabled={pin.trim() === ''} data-testid="pin-submit">
            Synchronisieren
          </Button>
        </>
      }
    >
      <form
        data-testid="pin-dialog"
        onSubmit={(event) => {
          event.preventDefault()
          submit()
        }}
        className="flex flex-col gap-2"
      >
        <label className="flex flex-col gap-1 text-small text-text-secondary">
          PIN
          <input
            type="password"
            name="pin"
            autoComplete="off"
            spellCheck={false}
            autoFocus
            data-testid="pin-input"
            value={pin}
            onChange={(event) => setPin(event.target.value)}
            className="min-h-10 rounded-control border border-line bg-surface-2 px-3 text-input text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent touch:min-h-12"
          />
        </label>
        <p className="text-small text-text-secondary">
          Die PIN wird nicht gespeichert und nur an die eigene Bank uebermittelt.
        </p>
      </form>
    </Dialog>
  )
}
