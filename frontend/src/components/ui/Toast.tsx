/* eslint-disable react-refresh/only-export-components --
 * Bewusst unterdrueckt: Diese Datei traegt neben den Toast-Komponenten den
 * Kontext-Hook (F-DES-08), damit der Hinweis-Toast ohne DOM-Props nutzbar ist -
 * dasselbe Muster wie app/providers.tsx (T-124). */
import { X } from 'lucide-react'
import type { ReactNode } from 'react'
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'

import { cn } from './focusRing'
import { IconButton } from './IconButton'

/**
 * Hinweis-Toast fuer Meldungen und Fehler (z. B. "Wurde zwischenzeitlich
 * geaendert" bei HTTP 409). Er erscheint unten ueber der Oberflaeche, blendet
 * nach kurzer Zeit aus und laesst sich mit Tastatur oder Touch schliessen
 * (F-MOB-09). Fehler melden sich als `role="alert"` (sofort), Hinweise und
 * Erfolge als `role="status"`. Nur Tokens (F-DES-09).
 */

export type ToastTone = 'info' | 'success' | 'error'

export interface ToastMessage {
  id: number
  tone: ToastTone
  text: string
}

/** Anzeigedauer eines Toasts in Millisekunden. */
export const TOAST_DURATION_MS = 5000

interface ToastContextValue {
  showToast: (text: string, tone?: ToastTone) => void
  dismissToast: (id: number) => void
}

const ToastContext = createContext<ToastContextValue | null>(null)

const toneClasses: Record<ToastTone, string> = {
  info: 'border-line bg-surface-2 text-text-primary',
  success: 'border-success/40 bg-surface-2 text-text-primary',
  error: 'border-error/40 bg-surface-2 text-text-primary',
}

const toneAccentClasses: Record<ToastTone, string> = {
  info: 'bg-accent',
  success: 'bg-success',
  error: 'bg-error',
}

export interface ToastProps {
  message: ToastMessage
  onDismiss: (id: number) => void
}

/** Einzelner Hinweis mit Akzentrand, Text und Schliessen-Schaltflaeche. */
export function Toast({ message, onDismiss }: ToastProps) {
  useEffect(() => {
    const handle = window.setTimeout(() => onDismiss(message.id), TOAST_DURATION_MS)
    return () => window.clearTimeout(handle)
  }, [message.id, onDismiss])

  return (
    <div
      role={message.tone === 'error' ? 'alert' : 'status'}
      className={cn(
        'pointer-events-auto flex items-start gap-2 overflow-hidden rounded-card border p-3 shadow-card',
        toneClasses[message.tone],
      )}
    >
      <span aria-hidden="true" className={cn('mt-0.5 h-4 w-1 shrink-0 rounded-pill', toneAccentClasses[message.tone])} />
      <span className="min-w-0 flex-1 text-body">{message.text}</span>
      <IconButton label="Hinweis schliessen" onClick={() => onDismiss(message.id)} className="-m-1 shrink-0">
        <X aria-hidden="true" className="size-4" />
      </IconButton>
    </div>
  )
}

/** Stellt `useToast` bereit und zeichnet die Toast-Spalte unten (F-DES-08). */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [messages, setMessages] = useState<ToastMessage[]>([])
  const nextId = useRef(1)

  const dismissToast = useCallback((id: number) => {
    setMessages((current) => current.filter((message) => message.id !== id))
  }, [])

  const showToast = useCallback((text: string, tone: ToastTone = 'info') => {
    const id = nextId.current
    nextId.current += 1
    setMessages((current) => [...current, { id, tone, text }])
  }, [])

  const value = useMemo<ToastContextValue>(() => ({ showToast, dismissToast }), [showToast, dismissToast])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed inset-x-0 bottom-0 z-[60] flex flex-col gap-2 p-4 pb-[calc(env(safe-area-inset-bottom)+1rem)]">
        {messages.map((message) => (
          <Toast key={message.id} message={message} onDismiss={dismissToast} />
        ))}
      </div>
    </ToastContext.Provider>
  )
}

/** Zugriff auf `showToast`/`dismissToast` (nur innerhalb von {@link ToastProvider}). */
export function useToast(): ToastContextValue {
  const value = useContext(ToastContext)
  if (value === null) {
    throw new Error('useToast muss innerhalb von <ToastProvider> verwendet werden.')
  }
  return value
}
