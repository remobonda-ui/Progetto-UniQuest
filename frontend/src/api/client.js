export class ApiError extends Error {
  constructor(status, message, fieldErrors = {}) {
    super(message)
    this.status = status
    this.fieldErrors = fieldErrors
  }
}

let clockOffset = 0
let handleUnauthorized = () => {}

export const serverNow = () => Date.now() + clockOffset

export function onUnauthorized(handler) {
  handleUnauthorized = handler
}

function syncClock(res) {
  const offset = Date.parse(res.headers.get('date')) - Date.now()
  if (Math.abs(offset - clockOffset) > 2000) clockOffset = offset
}

export async function api(path, { method = 'GET', body } = {}) {
  let res
  try {
    res = await fetch(`/api${path}`, {
      method,
      credentials: 'include',
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'Server non raggiungibile.')
  }
  syncClock(res)
  if (res.status === 401) handleUnauthorized()
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    throw new ApiError(res.status, data?.detail ?? `Errore ${res.status}`, data?.errors ?? {})
  }
  return data
}
