/**
 * Kleiner fetch-Wrapper und Fehlertypen fuer die API (F-UI-04).
 *
 * Der Wrapper spricht ausschliesslich mit dem eigenen Server (gleiche Herkunft,
 * `credentials: "same-origin"`), sendet und empfaengt JSON und uebersetzt das
 * einheitliche Fehlerformat (`{code, message, details}`) in einen `ApiError`.
 * Der Sonderfall 409 (optimistisches Sperren, F-CON-02) wird als
 * `ConflictError` geworfen und traegt den aktuellen Stand im Feld `current`.
 */

/** Stabiler Code fuer den Versionskonflikt (F-CON-02, siehe `docs/api.md`). */
export const CODE_CONFLICT = 'conflict'

/** Eigener Code fuer einen fehlgeschlagenen Netzaufruf (nicht vom Server). */
export const CODE_NETWORK = 'network_error'

const NETWORK_MESSAGE = 'Der Server ist nicht erreichbar. Bitte die Verbindung pruefen.'

/** Maschinenlesbare Zusatzangaben der Fehlerantwort (`details`). */
export type ApiDetails = Record<string, unknown>

/** Zusaetzliche Abfrageparameter einer Anfrage (werden in die URL kodiert). */
export type QueryParams = Record<string, string | number | boolean | null | undefined>

/** Optionen des Wrappers; der Koerper wird als JSON serialisiert. */
export interface ApiRequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: QueryParams
  signal?: AbortSignal
  headers?: HeadersInit
  keepalive?: boolean
}

/** Fehler einer API-Antwort im einheitlichen Format (F-UI-04). */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: ApiDetails
  readonly current: unknown

  constructor(
    status: number,
    code: string,
    message: string,
    details: ApiDetails = {},
    current: unknown = null,
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
    this.current = current
  }
}

/**
 * Versionskonflikt (HTTP 409): der Server liefert den aktuellen Stand in
 * `current`. Der Typ des Stands ist dem Aufrufer bekannt (F-CON-02).
 */
export class ConflictError<Current = unknown> extends ApiError {
  declare readonly current: Current

  constructor(message: string, details: ApiDetails, current: Current) {
    super(409, CODE_CONFLICT, message, details, current)
    this.name = 'ConflictError'
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isAbortError(cause: unknown): boolean {
  return cause instanceof DOMException && cause.name === 'AbortError'
}

/** Standardcode je HTTP-Status, wenn die Antwort keinen Code traegt (F-UI-04). */
const STATUS_CODES: Readonly<Record<number, string>> = {
  400: 'validation_error',
  401: 'unauthorized',
  403: 'unauthorized',
  404: 'not_found',
  405: 'method_not_allowed',
  409: 'conflict',
  413: 'payload_too_large',
  415: 'domain_error',
  422: 'validation_error',
  500: 'internal_error',
}

/** Deutscher Klartext je HTTP-Status, wenn die Antwort keine Meldung traegt. */
const STATUS_MESSAGES: Readonly<Record<number, string>> = {
  400: 'Die Anfrage ist ungueltig.',
  401: 'Die Anmeldung fehlt oder ist abgelaufen.',
  403: 'Die Anmeldung fehlt oder ist abgelaufen.',
  404: 'Die angeforderte Ressource wurde nicht gefunden.',
  405: 'Diese Methode ist fuer die Route nicht zulaessig.',
  409: 'Der Datensatz wurde zwischenzeitlich auf einem anderen Geraet geaendert.',
  413: 'Die Anfrage ist zu gross.',
  415: 'Der Inhaltstyp der Anfrage wird nicht unterstuetzt.',
  422: 'Die Anfrage ist ungueltig.',
  500: 'Unerwarteter Serverfehler.',
}

/** Baut die URL samt kodierten Abfrageparametern; `null`/`undefined` entfallen. */
function buildUrl(path: string, query?: QueryParams): string {
  if (query === undefined) {
    return path
  }
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null) {
      continue
    }
    params.append(key, String(value))
  }
  const search = params.toString()
  if (search === '') {
    return path
  }
  return path.includes('?') ? `${path}&${search}` : `${path}?${search}`
}

function buildHeaders(headers: HeadersInit | undefined, hasJsonBody: boolean): Headers {
  const merged = new Headers(headers)
  if (!merged.has('Accept')) {
    merged.set('Accept', 'application/json')
  }
  if (hasJsonBody && !merged.has('Content-Type')) {
    merged.set('Content-Type', 'application/json')
  }
  return merged
}

/** Uebersetzt eine Fehlerantwort in einen `ApiError` bzw. `ConflictError`. */
async function readError(response: Response): Promise<ApiError> {
  let raw: unknown
  try {
    raw = await response.json()
  } catch {
    raw = null
  }
  const body = isRecord(raw) ? raw : {}
  const code =
    typeof body.code === 'string' && body.code !== ''
      ? body.code
      : (STATUS_CODES[response.status] ?? 'api_error')
  const message =
    typeof body.message === 'string' && body.message !== ''
      ? body.message
      : (STATUS_MESSAGES[response.status] ?? `Anfrage fehlgeschlagen (Status ${response.status}).`)
  const details = isRecord(body.details) ? body.details : {}
  const current = 'current' in body ? body.current : null

  if (response.status === 409) {
    return new ConflictError(message, details, current)
  }
  return new ApiError(response.status, code, message, details, current)
}

/**
 * Fuehrt eine JSON-Anfrage gegen die eigene API aus (F-UI-04).
 *
 * @throws {ConflictError} HTTP 409 mit dem aktuellen Stand in `current`.
 * @throws {ApiError} jeder andere Fehlerstatus sowie ein Netzwerkfehler
 *   (Status 0, Code `network_error`); ein Abbruch ueber `signal` wird als
 *   Originalfehler weitergereicht.
 */
export async function apiFetch<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const { method = 'GET', body, query, signal, headers, keepalive } = options
  const init: RequestInit = {
    method,
    credentials: 'same-origin',
    headers: buildHeaders(headers, body !== undefined),
  }
  if (body !== undefined) {
    init.body = JSON.stringify(body)
  }
  if (signal !== undefined) {
    init.signal = signal
  }
  if (keepalive !== undefined) {
    init.keepalive = keepalive
  }

  let response: Response
  try {
    response = await fetch(buildUrl(path, query), init)
  } catch (cause) {
    if (isAbortError(cause)) {
      throw cause
    }
    throw new ApiError(0, CODE_NETWORK, NETWORK_MESSAGE, {}, null)
  }

  if (!response.ok) {
    throw await readError(response)
  }
  if (response.status === 204) {
    return undefined as T
  }
  const text = await response.text()
  if (text === '') {
    return undefined as T
  }
  return JSON.parse(text) as T
}

/** Bequemer Lesezugriff (GET) auf die API (F-UI-04). */
export function apiGet<T>(path: string, options: Omit<ApiRequestOptions, 'method' | 'body'> = {}): Promise<T> {
  return apiFetch<T>(path, { ...options, method: 'GET' })
}
