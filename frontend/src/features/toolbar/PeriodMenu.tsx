/**
 * Zeitraum-Menue der Listen-Toolbar (T-147, F-SUC-04).
 *
 * Das Kalender-Symbol oeffnet die Auswahl 30 / 90 / 365 (Standard) / laufendes
 * Jahr / Vorjahr / frei von-bis / alle. Auf dem Desktop ein Radix-Dropdown, im
 * Touch-Modus ein Bottom-Sheet (F-MOB-06); der Ausloeser ist immer sichtbar
 * (F-MOB-09). Der aktive Zeitraum traegt ein Haken-Symbol.
 *
 * Der Zeitraum "frei von-bis" setzt hier nur die Auswahl; die nativen
 * Datumsfelder (von/bis) rendert die Toolbar direkt darunter, sobald
 * `period === "custom"` gilt (die Datumsfelder gehoeren nicht in ein
 * Dropdown-Menue, dessen Tastatursteuerung das Tippen abfangen wuerde).
 */

import { CalendarDays, Check } from 'lucide-react'

import type { TransactionPeriod } from '../../api/types'
import { AdaptiveMenu, type AdaptiveMenuItem } from '../../components/ui/AdaptiveMenu'
import { IconButton } from '../../components/ui/IconButton'

/** Auswaehlbarer Zeitraum mit deutscher Beschriftung. */
interface PeriodOption {
  period: TransactionPeriod
  label: string
}

/** Zeitraeume in fester Reihenfolge (F-SUC-04); `365` ist der Standard. */
const PERIOD_OPTIONS: readonly PeriodOption[] = [
  { period: '30', label: 'Letzte 30 Tage' },
  { period: '90', label: 'Letzte 90 Tage' },
  { period: '365', label: 'Letzte 365 Tage' },
  { period: 'current_year', label: 'Laufendes Jahr' },
  { period: 'previous_year', label: 'Vorjahr' },
  { period: 'custom', label: 'Frei von-bis' },
  { period: 'all', label: 'Alle' },
]

export interface PeriodMenuProps {
  /** Aktueller Zeitraum (F-SUC-04). */
  period: TransactionPeriod
  /** Waehlt einen Zeitraum (Filterwechsel als neuer Verlaufseintrag). */
  onSelect: (period: TransactionPeriod) => void
}

export function PeriodMenu({ period, onSelect }: PeriodMenuProps) {
  const items: AdaptiveMenuItem[] = PERIOD_OPTIONS.map((option) => {
    const active = option.period === period
    return {
      label: option.label,
      icon: active ? <Check aria-hidden="true" className="size-4" /> : undefined,
      onSelect: () => onSelect(option.period),
    }
  })

  return (
    <AdaptiveMenu
      label="Zeitraum"
      sheetTitle="Zeitraum"
      trigger={
        <IconButton label="Zeitraum waehlen" data-testid="toolbar-period">
          <CalendarDays aria-hidden="true" className="size-5" />
        </IconButton>
      }
      items={items}
    />
  )
}
