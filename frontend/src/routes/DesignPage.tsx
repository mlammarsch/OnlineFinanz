import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, ChevronDown, MoreVertical, Pencil, Plus, Star, Trash2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router'

import { apiGet } from '../api/client'
import { queryKeys } from '../api/keys'
import type { AppInfo } from '../api/types'
import { AdaptiveMenu } from '../components/ui/AdaptiveMenu'
import { Amount } from '../components/ui/Amount'
import { Badge } from '../components/ui/Badge'
import { BankAvatar } from '../components/ui/BankAvatar'
import { BottomSheet } from '../components/ui/BottomSheet'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { Checkbox } from '../components/ui/Checkbox'
import { Collapsible } from '../components/ui/Collapsible'
import { ConflictDialog } from '../components/ui/ConflictDialog'
import type { ConflictField } from '../components/ui/ConflictDialog'
import { Dialog, DialogClose } from '../components/ui/Dialog'
import { IconButton } from '../components/ui/IconButton'
import { Skeleton } from '../components/ui/Skeleton'
import { Toast } from '../components/ui/Toast'

/**
 * Seite `/design` (F-DES-10): Uebersicht aller Komponenten des Design-Systems.
 *
 * Nur im Entwicklungsmodus erreichbar: Die Seite fragt `GET /api/app-info`
 * (F-UI-05) ab und zeigt den Katalog ausschliesslich, wenn der Server
 * `dev_mode=true` meldet; sonst erscheint ein Hinweis mit Rueckweg. Der Katalog
 * steht in zwei Spalten nebeneinander - links hell (Vorgabefarben), rechts mit
 * der Klasse `.dark` (Farbtokens aus `styles/tokens.css`, F-DES-05). Beide
 * Spalten zeigen dieselben Bausteine: Farb-, Schrift-, Radien- und
 * Abstandstokens sowie alle Komponenten aus `components/ui` samt Zustaenden
 * (aktiv, deaktiviert, Fokus, Skeleton, Betrag positiv/negativ/null,
 * Bankkennzeichen mit Bild und Initialen, Bottom-Sheet- und Menue-Ausloeser)
 * und einer Touch-Groessen-Vorschau (F-MOB-02/03).
 *
 * Es werden ausschliesslich Design-Tokens verwendet (F-DES-09); es gibt keine
 * festen Farben, Radien oder Abstaende und keine Anfragen an fremde Server
 * (N-SEC-05, Review-Checkliste AGENTS.md). Das Beispiellogo ist ein
 * eingebettetes `data:`-SVG, keine Netzabfrage.
 */

/** Leerer Rueckruf fuer die Demonstrationsbausteine ohne eigene Wirkung. */
const noop = (): void => {}

/** Beispielfelder fuer den Konfliktdialog (F-CON-02): zwei abweichende Staende. */
const CONFLICT_SAMPLE_FIELDS: readonly ConflictField[] = [
  { key: 'notiz', label: 'Notiz', mine: 'Rechnung geprueft.', current: 'Rechnung noch offen.' },
  { key: 'referenz', label: 'Externe Referenz', mine: 'RE-2026-0007', current: 'RE-2026-0006' },
]

interface Swatch {
  /** Name des Tokens, wie er in `styles/tokens.css` steht. */
  label: string
  /** Utility-Klasse des Tokens (statisch, damit Tailwind sie findet). */
  className: string
}

/** Flaechen-Tokens als Farbfelder (F-DES-05). */
const SURFACE_SWATCHES: readonly Swatch[] = [
  { label: 'background', className: 'bg-background' },
  { label: 'surface-1', className: 'bg-surface-1' },
  { label: 'surface-2', className: 'bg-surface-2' },
  { label: 'surface-3', className: 'bg-surface-3' },
  { label: 'line', className: 'bg-line' },
]

/** Vordergrund-Tokens als Textfarbe auf `surface-1` (F-DES-05). */
const FOREGROUND_SWATCHES: readonly Swatch[] = [
  { label: 'text-primary', className: 'text-text-primary' },
  { label: 'text-secondary', className: 'text-text-secondary' },
  { label: 'accent', className: 'text-accent' },
  { label: 'success', className: 'text-success' },
  { label: 'error', className: 'text-error' },
  { label: 'warning', className: 'text-warning' },
]

/** Schriftstufen der Tokens (F-DES-01/02). */
const FONT_SAMPLES: readonly Swatch[] = [
  { label: 'text-small', className: 'text-small' },
  { label: 'text-body', className: 'text-body' },
  { label: 'text-balance', className: 'text-balance' },
  { label: 'text-total', className: 'text-total' },
]

/** Radien der Tokens (F-DES-03). */
const RADIUS_SAMPLES: readonly Swatch[] = [
  { label: 'rounded-control', className: 'rounded-control' },
  { label: 'rounded-card', className: 'rounded-card' },
  { label: 'rounded-sheet', className: 'rounded-sheet' },
  { label: 'rounded-pill', className: 'rounded-pill' },
]

/** Stufen des 4-px-Abstandsrasters (F-DES-04). */
const SPACING_SAMPLES: readonly Swatch[] = [
  { label: '1 (4 px)', className: 'w-1' },
  { label: '2 (8 px)', className: 'w-2' },
  { label: '3 (12 px)', className: 'w-3' },
  { label: '4 (16 px)', className: 'w-4' },
  { label: '6 (24 px)', className: 'w-6' },
  { label: '8 (32 px)', className: 'w-8' },
]

/**
 * Beispiellogo fuer den Bild-Zweig des Bankkennzeichens (F-KTO-08 Stufe 1/2).
 *
 * Eingebettetes `data:`-SVG ohne Farbwerte im Quelltext (Vorgabefuellung eines
 * SVG ist Schwarz); es entsteht keine Anfrage an einen fremden Server (N-SEC-05).
 */
const SAMPLE_BANK_ICON = `data:image/svg+xml;utf8,${encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="6"/><polygon points="6,17 12,11 18,17"/></svg>',
)}`

/** Abschnitt des Katalogs mit Ueberschrift und Trennlinie. */
function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-3 border-t border-line pt-4 first:border-t-0 first:pt-0">
      <h3 className="text-body font-semibold">{title}</h3>
      {children}
    </section>
  )
}

/** Untergruppe innerhalb des Komponentenabschnitts (flexible Reihe). */
function Row({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-2">
      <h4 className="text-small font-semibold text-text-secondary">{title}</h4>
      <div className="flex flex-wrap items-center gap-3">{children}</div>
    </div>
  )
}

/** Alle Tokens und Komponenten - identisch in beiden Farbspalten gerendert. */
function Catalog() {
  return (
    <div className="flex flex-col gap-5">
      <Section title="Farb-Tokens">
        <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {SURFACE_SWATCHES.map((swatch) => (
            <li key={swatch.label} className="flex flex-col gap-1">
              <span
                data-swatch={swatch.label}
                aria-hidden="true"
                className={`h-10 rounded-control border border-line ${swatch.className}`}
              />
              <span className="text-small text-text-secondary">{swatch.label}</span>
            </li>
          ))}
        </ul>
        <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {FOREGROUND_SWATCHES.map((swatch) => (
            <li key={swatch.label} className="flex flex-col gap-1">
              <span
                className={`flex h-10 items-center justify-center rounded-control border border-line bg-surface-1 text-body font-semibold ${swatch.className}`}
              >
                Aa
              </span>
              <span className="text-small text-text-secondary">{swatch.label}</span>
            </li>
          ))}
          <li className="flex flex-col gap-1">
            <span className="flex h-10 items-center justify-center rounded-control border border-line bg-accent text-body font-semibold text-on-accent">
              Aa
            </span>
            <span className="text-small text-text-secondary">on-accent</span>
          </li>
        </ul>
      </Section>

      <Section title="Schriftstufen">
        <div className="flex flex-col gap-2">
          {FONT_SAMPLES.map((font) => (
            <p key={font.label} className={`${font.className} text-text-primary`}>
              {font.label}: Finanzuebersicht 123.456,78
            </p>
          ))}
          <p className="text-body font-semibold text-text-primary">font-semibold: Kontoname</p>
          <p className="text-body font-bold text-text-primary">font-bold: Gesamtsaldo</p>
        </div>
      </Section>

      <Section title="Radien">
        <div className="flex flex-wrap items-end gap-3">
          {RADIUS_SAMPLES.map((radius) => (
            <div key={radius.label} className="flex flex-col items-center gap-1">
              <span aria-hidden="true" className={`size-12 border border-line bg-surface-3 ${radius.className}`} />
              <span className="text-small text-text-secondary">{radius.label}</span>
            </div>
          ))}
        </div>
      </Section>

      <Section title="Abstaende">
        <ul className="flex flex-col gap-2">
          {SPACING_SAMPLES.map((step) => (
            <li key={step.label} className="flex items-center gap-3">
              <span aria-hidden="true" className={`h-3 rounded-pill bg-accent ${step.className}`} />
              <span className="text-small text-text-secondary">{step.label}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Komponenten">
        <div className="flex flex-col gap-4">
          <Row title="Schaltflaechen">
            <Button data-testid="design-button">Primaer</Button>
            <Button variant="secondary">Sekundaer</Button>
            <Button variant="ghost">Geist</Button>
            <Button disabled>Deaktiviert</Button>
            <Button className="ring-2 ring-accent ring-offset-2 ring-offset-background">Fokus</Button>
          </Row>

          <Row title="Symbolschaltflaechen">
            <IconButton label="Favorit">
              <Star aria-hidden="true" className="size-5" />
            </IconButton>
            <IconButton label="Deaktivierte Aktion" disabled>
              <Trash2 aria-hidden="true" className="size-5" />
            </IconButton>
          </Row>

          <Row title="Karten">
            <Card data-testid="design-card" className="w-48">
              <p className="text-body font-semibold">Karte</p>
              <p className="text-small text-text-secondary">Normale Flaeche</p>
            </Card>
            <Card active className="w-48">
              <p className="text-body font-semibold">Aktive Karte</p>
              <p className="text-small text-text-secondary">Ausgewaehlter Zustand</p>
            </Card>
          </Row>

          <Row title="Marken">
            <Badge>3</Badge>
            <Badge variant="status" tone="neutral">
              Offen
            </Badge>
            <Badge variant="status" tone="accent">
              Neu
            </Badge>
            <Badge variant="status" tone="success">
              Geprueft
            </Badge>
            <Badge variant="status" tone="error">
              Fehler
            </Badge>
            <Badge variant="status" tone="warning">
              Vorgemerkt
            </Badge>
          </Row>

          <Row title="Kontrollkaestchen">
            <Checkbox label="Ungeprueft">Ungeprueft</Checkbox>
            <Checkbox label="Geprueft" defaultChecked>
              Geprueft
            </Checkbox>
            <Checkbox label="Deaktiviert" disabled>
              Deaktiviert
            </Checkbox>
          </Row>

          <div className="flex flex-col gap-2">
            <h4 className="text-small font-semibold text-text-secondary">Betraege</h4>
            <div className="flex flex-col items-start gap-1">
              <Amount cents={123456} size="heading" />
              <Amount cents={-5000} />
              <Amount cents={0} />
              <Amount cents={-123456} size="total" />
            </div>
          </div>

          <div className="flex flex-col gap-2">
            <h4 className="text-small font-semibold text-text-secondary">Ladeplatzhalter</h4>
            <div className="flex flex-col gap-2">
              <Skeleton className="h-4 w-40" />
              <Skeleton className="h-4 w-24" />
              <Skeleton circle className="size-10" />
            </div>
          </div>

          <Row title="Bankkennzeichen">
            <BankAvatar name="Beispielbank" iconUrl={SAMPLE_BANK_ICON} />
            <BankAvatar name="Demo Girokonto" />
            <BankAvatar name="Sparkasse" />
          </Row>

          <div className="flex flex-col gap-2">
            <h4 className="text-small font-semibold text-text-secondary">Aufklappen</h4>
            <Collapsible
              defaultOpen
              trigger={
                <Button variant="secondary">
                  <ChevronDown aria-hidden="true" className="size-4" />
                  Aufklappen
                </Button>
              }
            >
              <p className="pt-2 text-body text-text-secondary">
                Ausgeklappter Inhalt mit Bewegungstoken (F-DES-08).
              </p>
            </Collapsible>
          </div>

          <Row title="Bottom-Sheet-Ausloeser">
            <BottomSheet title="Beispiel-Sheet" trigger={<Button variant="secondary">Sheet oeffnen</Button>}>
              <p className="p-3 text-body">Inhalt des Bottom-Sheets (F-MOB-06).</p>
            </BottomSheet>
          </Row>

          <Row title="Menue-Ausloeser">
            <AdaptiveMenu
              label="Beispielmenue"
              trigger={
                <IconButton label="Weitere Aktionen">
                  <MoreVertical aria-hidden="true" className="size-5" />
                </IconButton>
              }
              items={[
                { label: 'Bearbeiten', icon: <Pencil aria-hidden="true" className="size-4" />, onSelect: noop },
                { label: 'Neu', icon: <Plus aria-hidden="true" className="size-4" />, onSelect: noop },
                { label: 'Deaktiviert', disabled: true, onSelect: noop },
                {
                  label: 'Loeschen',
                  tone: 'danger',
                  icon: <Trash2 aria-hidden="true" className="size-4" />,
                  onSelect: noop,
                },
              ]}
            />
          </Row>

          <div className="flex flex-col gap-2">
            <h4 className="text-small font-semibold text-text-secondary">Hinweise</h4>
            <div className="flex max-w-sm flex-col gap-2">
              <Toast message={{ id: 1, tone: 'info', text: 'Hinweis: gespeichert.' }} onDismiss={noop} />
              <Toast
                message={{ id: 2, tone: 'error', text: 'Fehler: Wurde zwischenzeitlich geaendert.' }}
                onDismiss={noop}
              />
            </div>
          </div>
        </div>
      </Section>

      <Section title="Dialoge">
        <div className="flex flex-col gap-4">
          <Row title="Dialog">
            <Dialog
              title="Beispiel-Dialog"
              description="Zentriertes Panel am Desktop, im Touch-Modus bildschirmfuellend."
              trigger={<Button variant="secondary">Dialog oeffnen</Button>}
              footer={
                <>
                  <DialogClose>
                    <Button variant="secondary" className="touch:w-full" onClick={noop}>
                      Abbrechen
                    </Button>
                  </DialogClose>
                  <Button className="touch:w-full" onClick={noop}>
                    Speichern
                  </Button>
                </>
              }
            >
              <p className="text-body text-text-primary">
                Inhalt des Dialogs mit Radius 16 px am Desktop (F-DES-03) und sicherer Aktionsleiste unten im
                Touch-Modus (F-MOB-06, F-MOB-12).
              </p>
            </Dialog>
          </Row>

          <Row title="Konfliktdialog">
            <ConflictDialog
              trigger={<Button variant="secondary">Konflikt anzeigen</Button>}
              fields={CONFLICT_SAMPLE_FIELDS}
              onTakeMine={noop}
              onKeepCurrent={noop}
            />
          </Row>
        </div>
      </Section>

      <Section title="Touch-Groessen">
        <div className="flex flex-wrap items-end gap-4">
          <div className="flex flex-col items-center gap-1">
            <span className="flex size-12 items-center justify-center rounded-control border border-line bg-surface-2 text-small">
              48
            </span>
            <span className="text-small text-text-secondary">Trefferflaeche 48 px</span>
          </div>
          <div className="flex flex-col items-center gap-1">
            <span className="flex h-16 w-40 items-center justify-center rounded-control border border-line bg-surface-2 text-body">
              Zeile
            </span>
            <span className="text-small text-text-secondary">Zeilenhoehe 64 px</span>
          </div>
        </div>
      </Section>
    </div>
  )
}

/** Beide Farbspalten nebeneinander; rechts erzwingt die Klasse `.dark` die Dark-Tokens. */
function CatalogColumns() {
  return (
    <div data-testid="design-catalog" className="grid gap-4 lg:grid-cols-2">
      <section
        data-testid="design-light"
        aria-label="Hell"
        className="flex flex-col gap-4 rounded-card border border-line bg-background p-4 text-text-primary"
      >
        <h2 className="text-body font-semibold">Hell</h2>
        <Catalog />
      </section>
      <section
        data-testid="design-dark"
        aria-label="Dunkel"
        className="dark flex flex-col gap-4 rounded-card border border-line bg-background p-4 text-text-primary"
      >
        <h2 className="text-body font-semibold">Dunkel</h2>
        <Catalog />
      </section>
    </div>
  )
}

/** Ladezustand als Skeletons (F-DES-08), solange `app-info` noch laeuft. */
function LoadingState() {
  return (
    <div className="grid gap-4 lg:grid-cols-2" aria-busy="true">
      {[0, 1].map((index) => (
        <div key={index} className="flex flex-col gap-3 rounded-card border border-line bg-surface-1 p-4">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-4 w-32" />
          <Skeleton className="h-24 w-full" />
        </div>
      ))}
    </div>
  )
}

/** Hinweis statt Katalog (kein Entwicklungsmodus oder Ladefehler), mit Rueckweg. */
function UnavailableState({ text }: { text: string }) {
  return (
    <div className="flex flex-col items-start gap-3 rounded-card border border-line bg-surface-1 p-4">
      <p className="text-body text-text-secondary">{text}</p>
      <Link to="/" className="inline-flex items-center gap-2 rounded-control px-2 py-1 text-body text-accent touch:min-h-12">
        <ArrowLeft aria-hidden="true" className="size-5" />
        Zurueck zur Startseite
      </Link>
    </div>
  )
}

export default function DesignPage() {
  const { data, isPending, isError } = useQuery({
    queryKey: queryKeys.appInfo(),
    queryFn: () => apiGet<AppInfo>('/api/app-info'),
  })

  return (
    <main
      className="mx-auto flex min-h-dvh w-full max-w-6xl flex-col gap-4 p-4 md:p-6"
      aria-label="Design-Uebersicht"
    >
      <div>
        <Link
          to="/"
          className="inline-flex items-center gap-2 self-start rounded-control px-2 py-1 text-body text-text-secondary touch:min-h-12"
        >
          <ArrowLeft aria-hidden="true" className="size-5" />
          Zurueck
        </Link>
      </div>
      <header className="flex flex-col gap-1">
        <h1 className="text-balance font-semibold">Design-Uebersicht</h1>
        <p className="text-body text-text-secondary">
          Alle Komponenten in Hell und Dunkel, nur im Entwicklungsmodus (F-DES-10).
        </p>
      </header>
      {isPending ? <LoadingState /> : null}
      {isError ? <UnavailableState text="Die App-Informationen konnten nicht geladen werden." /> : null}
      {data !== undefined && !data.dev_mode ? (
        <UnavailableState text="Die Design-Uebersicht ist nur im Entwicklungsmodus verfuegbar." />
      ) : null}
      {data !== undefined && data.dev_mode ? <CatalogColumns /> : null}
    </main>
  )
}
