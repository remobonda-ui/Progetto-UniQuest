export class ApiError extends Error {
  constructor(status, message, fieldErrors = {}) {
    super(message)
    this.status = status
    this.fieldErrors = fieldErrors // per il 422: { password: "...", email: "..." }
  }
}

// Il backend risponde con { detail: "..." } e, per il 422, anche con { errors: { campo: messaggio } }
export async function api(path, { method = 'GET', body } = {}) {
  let res
  try {
    res = await fetch(`/api${path}`, {
      method,
      credentials: 'include', // invia il cookie access_token
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'Server non raggiungibile.')
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    throw new ApiError(res.status, data?.detail ?? `Errore ${res.status}`, data?.errors ?? {})
  }
  return data
}
