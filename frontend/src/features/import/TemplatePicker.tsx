/**
 * Vorlagen-Auswahl des Import-Schritts "Zuordnung" (T-156; F-IMP-05, F-CON-02).
 *
 * Der Baustein schlaegt die fuer das Konto passenden Vorlagen vor
 * (``GET /api/import-templates?account_id=``, kontospezifische zuerst,
 * F-IMP-05), wendet eine Vorlage auf die aktuelle Zuordnung an, speichert die
 * aktuelle Zuordnung als neue Vorlage (``POST``) und aktualisiert eine Vorlage
 * mit Versionspruefung (``PATCH``). Ein Versionskonflikt (HTTP 409) oeffnet den
 * bestehenden {@link ConflictDialog} mit beiden Staenden (F-CON-02): "Meinen
 * Stand uebernehmen" sendet erneut mit der aktuellen Version, "Aktuellen Stand
 * behalten" uebernimmt die Servervorlage.
 *
 * Nur Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07), UI-Texte Deutsch,
 * keine Anfragen an fremde Server.
 */

import { useCallback, useEffect, useState } from 'react'
import type { ChangeEvent } from 'react'

import { ApiError, ConflictError, apiFetch, apiGet } from '../../api/client'
import type {
  ImportTemplate,
  ImportTemplateCreateRequest,
  ImportTemplateListResponse,
  ImportTemplateUpdateRequest,
} from '../../api/types'
import { Button } from '../../components/ui/Button'
import { ConflictDialog, type ConflictField } from '../../components/ui/ConflictDialog'
import { focusRing } from '../../components/ui/focusRing'
import { describeMapping, mappingFromTemplate, toMappingRequest, type MappingState } from './mappingModel'
import type { ImportCorrections } from './wizardModel'

/** Fester Klartext, wenn ein Fehler keine Meldung traegt. */
const GENERIC_ERROR = 'Die Vorlagen konnten nicht verarbeitet werden.'

/** Uebersetzt eine Ausnahme in deutschen Klartext; nie ein Geheimnis (N-SEC-02). */
function describeError(cause: unknown): string {
  if (cause instanceof ApiError && cause.message !== '') {
    return cause.message
  }
  return GENERIC_ERROR
}

const INPUT_CLASS = `min-h-10 rounded-control border border-line bg-surface-2 px-2 text-input text-text-primary ${focusRing} touch:min-h-12`

export interface TemplatePickerProps {
  /** Zielkonto fuer den Vorlagenvorschlag; ``null`` ohne Kontobezug. */
  accountId: number | null
  /** Erkannte Art (``csv``/``json``); bestimmt ``kind`` der Vorlage. */
  kind: string | null
  /** Aktuelle Zuordnung (Grundlage fuer Speichern/Aktualisieren). */
  mapping: MappingState
  /** Aufgeloeste CSV-Formatwerte; werden als Vorlagenoptionen mitgespeichert. */
  correction: ImportCorrections | null
  /** Uebernimmt das Mapping einer angewendeten Vorlage in den Assistenten. */
  onApply: (mapping: Record<string, unknown>) => void
}

export function TemplatePicker({ accountId, kind, mapping, correction, onApply }: TemplatePickerProps) {
  const [templates, setTemplates] = useState<ImportTemplate[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [conflict, setConflict] = useState<ImportTemplate | null>(null)

  const load = useCallback((): Promise<void> => {
    const query = accountId === null ? { limit: 100 } : { account_id: accountId, limit: 100 }
    return apiGet<ImportTemplateListResponse>('/api/import-templates', { query })
      .then((data) => {
        setTemplates(data.items)
        setSelectedId((current) => current ?? data.items[0]?.id ?? null)
      })
      .catch((cause: unknown) => {
        setError(describeError(cause))
      })
  }, [accountId])

  useEffect(() => {
    void load()
  }, [load])

  const templateKind = (): 'csv' | 'json' => (kind === 'json' ? 'json' : 'csv')

  const formatOptions = (): Partial<ImportTemplateCreateRequest> => {
    if (correction === null) {
      return {}
    }
    return {
      delimiter: correction.delimiter,
      encoding: correction.encoding,
      date_format: correction.date_format === '' ? null : correction.date_format,
      decimal_separator: correction.decimal_separator,
    }
  }

  const select = (event: ChangeEvent<HTMLSelectElement>): void => {
    const id = Number(event.target.value)
    setSelectedId(Number.isFinite(id) && id > 0 ? id : null)
    const chosen = templates.find((item) => item.id === id)
    if (chosen !== undefined) {
      setName(chosen.name)
    }
  }

  const applySelected = (): void => {
    const template = templates.find((item) => item.id === selectedId)
    if (template === undefined) {
      return
    }
    onApply(template.mapping)
    setName(template.name)
    setError(null)
    setMessage(`Vorlage "${template.name}" angewendet.`)
  }

  const save = async (): Promise<void> => {
    const trimmed = name.trim()
    if (trimmed === '') {
      return
    }
    setBusy(true)
    setError(null)
    setMessage(null)
    setConflict(null)
    try {
      const body: ImportTemplateCreateRequest = {
        name: trimmed,
        kind: templateKind(),
        account_id: accountId,
        mapping: toMappingRequest(mapping, kind),
        ...formatOptions(),
      }
      const template = await apiFetch<ImportTemplate>('/api/import-templates', { method: 'POST', body })
      await load()
      setSelectedId(template.id)
      setName(template.name)
      setMessage(`Vorlage "${template.name}" gespeichert.`)
    } catch (cause) {
      setError(describeError(cause))
    } finally {
      setBusy(false)
    }
  }

  const updateBody = (template: ImportTemplate, version: number): ImportTemplateUpdateRequest => ({
    version,
    name: name.trim() === '' ? template.name : name.trim(),
    kind: templateKind(),
    account_id: accountId,
    mapping: toMappingRequest(mapping, kind),
    ...formatOptions(),
  })

  const sendUpdate = async (template: ImportTemplate, version: number): Promise<void> => {
    setBusy(true)
    setError(null)
    try {
      const saved = await apiFetch<ImportTemplate>(`/api/import-templates/${template.id}`, {
        method: 'PATCH',
        body: updateBody(template, version),
      })
      await load()
      setSelectedId(saved.id)
      setName(saved.name)
      setMessage(`Vorlage "${saved.name}" aktualisiert.`)
      setConflict(null)
    } catch (cause) {
      if (cause instanceof ConflictError) {
        setConflict(cause.current as ImportTemplate)
      } else {
        setError(describeError(cause))
        setConflict(null)
      }
    } finally {
      setBusy(false)
    }
  }

  const update = (): void => {
    const template = templates.find((item) => item.id === selectedId)
    if (template === undefined) {
      return
    }
    setMessage(null)
    void sendUpdate(template, template.version)
  }

  const keepCurrent = (): void => {
    if (conflict === null) {
      return
    }
    setSelectedId(conflict.id)
    setName(conflict.name)
    onApply(conflict.mapping)
    setMessage(`Aktueller Stand der Vorlage "${conflict.name}" uebernommen.`)
    setConflict(null)
  }

  const conflictFields: ConflictField[] =
    conflict === null
      ? []
      : [
          { key: 'name', label: 'Name', mine: name.trim(), current: conflict.name },
          {
            key: 'mapping',
            label: 'Zuordnung',
            mine: describeMapping(mapping),
            current: describeMapping(mappingFromTemplate(conflict.mapping)),
          },
        ]

  return (
    <section
      data-testid="template-picker"
      className="flex flex-col gap-3 rounded-control border border-line bg-surface-2 p-3"
    >
      <p className="text-small font-semibold text-text-secondary">Vorlagen</p>

      <label className="flex flex-col gap-1 text-small text-text-secondary">
        Vorschlag fuer dieses Konto
        <select
          data-testid="template-select"
          disabled={busy}
          value={selectedId === null ? '' : String(selectedId)}
          onChange={select}
          className={INPUT_CLASS}
        >
          {templates.length === 0 ? <option value="">Keine Vorlage</option> : null}
          {templates.map((template) => (
            <option key={template.id} value={template.id}>
              {template.name}
            </option>
          ))}
        </select>
      </label>

      <div className="flex flex-wrap gap-2">
        <Button
          variant="secondary"
          data-testid="template-apply"
          disabled={busy || selectedId === null}
          onClick={applySelected}
        >
          Anwenden
        </Button>
      </div>

      <label className="flex flex-col gap-1 text-small text-text-secondary">
        Name der Vorlage
        <input
          type="text"
          data-testid="template-name"
          value={name}
          disabled={busy}
          placeholder="Vorlagenname"
          onChange={(event: ChangeEvent<HTMLInputElement>) => setName(event.target.value)}
          className={INPUT_CLASS}
        />
      </label>

      <div className="flex flex-wrap gap-2">
        <Button
          variant="secondary"
          data-testid="template-save"
          disabled={busy || name.trim() === ''}
          onClick={() => {
            void save()
          }}
        >
          Als Vorlage speichern
        </Button>
        <Button
          variant="secondary"
          data-testid="template-update"
          disabled={busy || selectedId === null}
          onClick={update}
        >
          Vorlage aktualisieren
        </Button>
      </div>

      {error !== null ? (
        <p role="alert" data-testid="template-error" className="text-body text-error">
          {error}
        </p>
      ) : null}
      {message !== null ? (
        <p data-testid="template-message" className="text-small text-text-secondary">
          {message}
        </p>
      ) : null}

      {conflict !== null ? (
        <ConflictDialog
          open={conflict !== null}
          onOpenChange={(next: boolean) => {
            if (!next) {
              setConflict(null)
            }
          }}
          fields={conflictFields}
          onTakeMine={() => {
            void sendUpdate(conflict, conflict.version)
          }}
          onKeepCurrent={keepCurrent}
        />
      ) : null}
    </section>
  )
}

export default TemplatePicker
