import { ArrowLeft, PanelRight, PanelRightClose } from 'lucide-react'
import { useState } from 'react'
import { Navigate, Route, Routes, useLocation, useNavigate, useParams } from 'react-router'

import AccountsPane from '../routes/AccountsPane'
import DesignPage from '../routes/DesignPage'
import DetailPane from '../routes/DetailPane'
import SetupPlaceholder from '../routes/SetupPlaceholder'
import TransactionsPane from '../routes/TransactionsPane'
import { cn } from '../components/ui/focusRing'
import { AccountSettings } from '../features/accounts/AccountSettings'
import { ArchiveView } from '../features/accounts/ArchiveView'
import { DuplicatesView } from '../features/duplicates/DuplicatesView'
import { OrdersOverview } from '../features/orders/OrdersOverview'
import { SelectionProvider } from '../features/selection/SelectionProvider'
import { BankErrorsSettings } from '../features/settings/BankErrorsSettings'
import { BanksSettings } from '../features/settings/BanksSettings'
import { GroupsSettings } from '../features/settings/GroupsSettings'
import { SettingsShell } from '../features/settings/SettingsShell'
import { SessionsSettings } from '../features/settings/SessionsSettings'
import { StatusSettings } from '../features/settings/StatusSettings'
import { FintsWizard } from '../features/setup/FintsWizard'
import { OfflineWizard } from '../features/setup/OfflineWizard'
import { StatusHint } from '../features/status/StatusHint'
import { ThemeSwitcher } from './providers'
import { StackNavigator } from './StackNavigator'

/**
 * Routing und App-Shell der Finanzuebersicht (F-UI-01, F-UI-03).
 *
 * React Router im Library-Modus (D6): jeder Navigationsschritt ist ein eigener
 * Verlaufseintrag, damit die Zurueck-Geste und der Browser-Zurueck funktionieren
 * (F-MOB-05). Die Shell zeigt die drei Bereiche Konten | Buchungen | Details:
 *
 * - ab 1280 px (xl) drei Spalten,
 * - 768-1279 px (md) zwei Spalten, Details als ein-/ausblendbare Seitenleiste,
 * - unter 768 px eine Spalte je Route als Stapel mit Slide-Uebergang
 *   ({@link StackNavigator}, T-137).
 *
 * Der Kopf und die Leisten beruecksichtigen die sicheren Bereiche des Geraets
 * (Notch, Home-Indikator; F-MOB-12).
 */

type ActivePane = 'accounts' | 'transactions' | 'detail'

const PANE_BASE = 'flex-col overflow-y-auto bg-background'

/** Kontenbereich: feste Breite ab der Zweispaltenansicht. */
function accountsClasses(active: boolean): string {
  return `${PANE_BASE} h-full min-h-0 shrink-0 border-line md:flex md:w-72 md:border-r xl:w-80 ${
    active ? 'flex' : 'hidden'
  }`
}

/** Buchungsbereich: fuellt den mittleren Platz. */
function transactionsClasses(active: boolean): string {
  return `${PANE_BASE} h-full min-h-0 min-w-0 flex-1 md:flex ${active ? 'flex' : 'hidden'}`
}

/**
 * Detailbereich: ab 1280 px feste dritte Spalte, darunter eine von rechts
 * einfahrende Seitenleiste (F-UI-03).
 */
function detailClasses(onDetail: boolean, panelVisible: boolean): string {
  return [
    PANE_BASE,
    'absolute inset-y-0 right-0 z-20 w-full border-line bg-surface-1 shadow-card md:max-w-sm',
    'xl:static xl:z-0 xl:w-96 xl:max-w-none xl:border-l xl:shadow-none',
    onDetail ? 'flex' : 'hidden',
    panelVisible ? 'md:flex' : 'md:hidden',
    'xl:flex',
  ].join(' ')
}

/** App-Shell um die drei Bereiche (F-UI-01, F-UI-03). */
function Shell() {
  const { accountId, groupId, transactionId, orderId } = useParams()
  const location = useLocation()
  const navigate = useNavigate()

  const onDetail = transactionId !== undefined || orderId !== undefined
  const onSearch = location.pathname === '/suche'
  const onTransactions =
    !onDetail && (accountId !== undefined || groupId !== undefined || onSearch)
  const activePane: ActivePane = onDetail ? 'detail' : onTransactions ? 'transactions' : 'accounts'

  const parentPath = onDetail
    ? accountId !== undefined
      ? `/konten/${accountId}`
      : `/gruppen/${groupId}`
    : onTransactions
      ? '/'
      : null

  // Seitenleiste der Zweispaltenansicht (F-UI-03): beim Wechsel auf eine
  // Buchung oeffnen, sonst per Schaltflaeche umschaltbar. Statt eines Effekts
  // wird die manuelle Wahl an den aktuellen Pfad gebunden - ein Routenwechsel
  // macht sie damit von selbst ungueltig (kein setState im Effekt).
  const [manual, setManual] = useState<{ path: string; open: boolean } | null>(null)
  const panelOpen = manual !== null && manual.path === location.pathname ? manual.open : false
  const panelVisible = onDetail || panelOpen

  const togglePanel = (): void => {
    if (panelVisible) {
      setManual({ path: location.pathname, open: false })
      if (onDetail && parentPath !== null) {
        navigate(parentPath)
      }
    } else {
      setManual({ path: location.pathname, open: true })
    }
  }

  // Zurueck-Schaltflaeche oben links (F-MOB-05): Geht im Verlauf zurueck, wenn es
  // einen vorigen Eintrag gibt (dann greift auch der Stapel-Slide); bei einem
  // direkten Einstieg ohne Verlauf fuehrt sie zum Elternbereich.
  const goBack = (): void => {
    const state = window.history.state as { idx?: number } | null
    if ((state?.idx ?? 0) > 0) {
      navigate(-1)
    } else if (parentPath !== null) {
      navigate(parentPath)
    }
  }

  return (
    <div className="flex h-dvh flex-col bg-background text-text-primary">
      <header
        data-testid="app-header"
        className={cn(
          'flex shrink-0 items-center justify-between gap-3 border-b border-line bg-surface-1 pb-2',
          // Sichere Bereiche oben und an den Seiten (Notch, F-MOB-12).
          'pt-[calc(var(--spacing)*2+env(safe-area-inset-top))]',
          'pl-[calc(var(--spacing)*3+env(safe-area-inset-left))] pr-[calc(var(--spacing)*3+env(safe-area-inset-right))]',
        )}
      >
        <div className="flex min-w-0 items-center gap-2">
          {parentPath !== null ? (
            <button
              type="button"
              data-testid="stack-back"
              onClick={goBack}
              aria-label="Zurueck"
              className="inline-flex items-center rounded-control px-2 py-1 text-text-secondary md:hidden touch:min-h-12 touch:min-w-12"
            >
              <ArrowLeft aria-hidden="true" className="size-5" />
            </button>
          ) : null}
          <span className="truncate text-body font-semibold">Finanzuebersicht</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={togglePanel}
            aria-pressed={panelOpen}
            aria-label="Details ein- oder ausblenden"
            className="hidden items-center rounded-control px-2 py-1 text-text-secondary md:inline-flex xl:hidden touch:min-h-12 touch:min-w-12"
          >
            {panelVisible ? (
              <PanelRightClose aria-hidden="true" className="size-5" />
            ) : (
              <PanelRight aria-hidden="true" className="size-5" />
            )}
          </button>
          <StatusHint />
          <ThemeSwitcher />
        </div>
      </header>

      <SelectionProvider>
        <StackNavigator>
          <section aria-label="Konten" className={accountsClasses(activePane === 'accounts')}>
            <AccountsPane />
          </section>
          <section aria-label="Buchungen" className={transactionsClasses(activePane === 'transactions')}>
            <TransactionsPane />
          </section>
          <section aria-label="Details" className={detailClasses(onDetail, panelVisible)}>
            <DetailPane />
          </section>
        </StackNavigator>
      </SelectionProvider>
    </div>
  )
}

/** Alle Routen der Anwendung; jede Shell-Route zeigt dieselbe dreispaltige Huelle. */
export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Shell />} />
      <Route path="/suche" element={<Shell />} />
      <Route path="/konten/:accountId" element={<Shell />} />
      <Route path="/konten/:accountId/buchung/:transactionId" element={<Shell />} />
      <Route path="/konten/:accountId/auftrag/:orderId" element={<Shell />} />
      <Route path="/gruppen/:groupId" element={<Shell />} />
      <Route path="/gruppen/:groupId/buchung/:transactionId" element={<Shell />} />

      {/* Einstellungsbereich mit Unternavigation (T-167): Desktop Seitenleiste,
          unter 768 px Stapel (SettingsShell). Die Abschnitte sind Einschubdateien. */}
      <Route path="/einstellungen" element={<SettingsShell />}>
        <Route path="banken" element={<BanksSettings />} />
        <Route path="bankfehler" element={<BankErrorsSettings />} />
        <Route path="gruppen" element={<GroupsSettings />} />
        <Route path="sitzungen" element={<SessionsSettings />} />
        <Route path="status" element={<StatusSettings />} />
      </Route>
      {/* Seiten ausserhalb der dreispaltigen Huelle (Einschubdateien, T-167). */}
      <Route path="/konten/:accountId/einstellungen" element={<AccountSettings />} />
      <Route path="/konten/:accountId/dubletten" element={<DuplicatesView />} />
      <Route path="/auftraege" element={<OrdersOverview />} />
      <Route path="/archiv" element={<ArchiveView />} />

      <Route path="/design" element={<DesignPage />} />
      <Route path="/einrichten/fints" element={<FintsWizard />} />
      <Route path="/einrichten/offline" element={<OfflineWizard />} />
      <Route path="/wiederherstellen" element={<SetupPlaceholder title="Backup wiederherstellen" />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
