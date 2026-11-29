import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, CODE_NETWORK, ConflictError, apiFetch, apiGet } from './client'

// Der Wrapper und das Fehlerformat (F-UI-04). `fetch` wird gemockt, es geht
// keine echte Anfrage an einen Server. Geprueft werden Erfolg, das
// einheitliche Fehlerformat, der Sonderfall 409 (F-CON-02) und der
// Netzwerkfehler.

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  })
}

/** Faengt die Ablehnung ein; ein unerwarteter Erfolg laesst den Test scheitern. */
async function captureError(promise: Promise<unknown>): Promise<unknown> {
  return promise.then(
    () => {
      throw new Error('Die Anfrage haette fehlschlagen muessen.')
    },
    (reason: unknown) => reason,
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('apiFetch Erfolgsfall (F-UI-04)', () => {
  it('liest JSON und sendet mit same-origin und Accept', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockResolvedValue(jsonResponse({ version: '0.1.0', dev_mode: false }))

    const result = await apiGet<{ version: string; dev_mode: boolean }>('/api/app-info')

    expect(result).toEqual({ version: '0.1.0', dev_mode: false })
    const [url, init] = fetchMock.mock.calls[0] ?? []
    expect(url).toBe('/api/app-info')
    expect(init?.method).toBe('GET')
    expect(init?.credentials).toBe('same-origin')
    const headers = new Headers(init?.headers)
    expect(headers.get('Accept')).toBe('application/json')
  })

  it('kodiert Abfrageparameter und laesst null/undefined weg', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockResolvedValue(jsonResponse({ items: [], next_cursor: null }))

    await apiGet('/api/accounts', {
      query: { limit: 50, archived: false, cursor: null, q: undefined },
    })

    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/accounts?limit=50&archived=false')
  })

  it('sendet Koerper als JSON mit Content-Type', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockResolvedValue(jsonResponse({ id: 1, checked: true }))

    await apiFetch('/api/transactions/1/checked', {
      method: 'PUT',
      body: { value: true, version: 2 },
    })

    const init = fetchMock.mock.calls[0]?.[1]
    expect(init?.body).toBe(JSON.stringify({ value: true, version: 2 }))
    const headers = new Headers(init?.headers)
    expect(headers.get('Content-Type')).toBe('application/json')
  })

  it('liefert bei 204 nichts zurueck', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))

    await expect(apiFetch('/api/sessions/1', { method: 'DELETE' })).resolves.toBeUndefined()
  })
})

describe('apiFetch Fehlerformat (F-UI-04)', () => {
  it('wirft bei 409 eine ConflictError mit aktuellem Stand (F-CON-02)', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockResolvedValue(
      jsonResponse(
        {
          code: 'conflict',
          message: 'Der Datensatz wurde zwischenzeitlich auf einem anderen Geraet geaendert.',
          details: {},
          current: { id: 1, version: 7 },
        },
        409,
      ),
    )

    const error = await captureError(
      apiFetch('/api/accounts/1', { method: 'PATCH', body: { version: 3 } }),
    )

    expect(error).toBeInstanceOf(ConflictError)
    expect(error).toBeInstanceOf(ApiError)
    const conflict = error as ConflictError<{ id: number; version: number }>
    expect(conflict.status).toBe(409)
    expect(conflict.code).toBe('conflict')
    expect(conflict.current).toEqual({ id: 1, version: 7 })
  })

  it('traegt code, message und details eines Validierungsfehlers (422)', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockResolvedValue(
      jsonResponse(
        {
          code: 'validation_error',
          message: 'Die Anfrage ist ungueltig.',
          details: { errors: [{ field: 'limit', message: 'Feld ist erforderlich' }] },
        },
        422,
      ),
    )

    const error = (await captureError(apiGet('/api/accounts', { query: { limit: 0 } }))) as ApiError

    expect(error).toBeInstanceOf(ApiError)
    expect(error).not.toBeInstanceOf(ConflictError)
    expect(error.status).toBe(422)
    expect(error.code).toBe('validation_error')
    expect(error.message).toBe('Die Anfrage ist ungueltig.')
    expect(error.details).toEqual({ errors: [{ field: 'limit', message: 'Feld ist erforderlich' }] })
  })

  it('faellt bei einer Nicht-JSON-Fehlerantwort auf Statuswerte zurueck', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockResolvedValue(new Response('<html>Fehler</html>', { status: 500 }))

    const error = (await captureError(apiGet('/api/accounts'))) as ApiError

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(500)
    expect(error.code).toBe('internal_error')
    expect(error.message).toBe('Unerwarteter Serverfehler.')
    expect(error.details).toEqual({})
  })

  it('uebersetzt einen Netzwerkfehler in ApiError mit Status 0', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'))

    const error = (await captureError(apiGet('/api/app-info'))) as ApiError

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(0)
    expect(error.code).toBe(CODE_NETWORK)
  })

  it('reicht einen Abbruch unveraendert weiter', async () => {
    const fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    const aborted = new DOMException('abgebrochen', 'AbortError')
    fetchMock.mockRejectedValue(aborted)

    const error = await captureError(apiGet('/api/app-info', { signal: new AbortController().signal }))

    expect(error).toBe(aborted)
  })
})
