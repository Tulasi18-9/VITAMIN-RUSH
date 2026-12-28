const BASE_URL = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'network_error', details = [], body = null } = {}) {
    super(message)
    this.name = 'ApiError'
    Object.assign(this, { status, code, details, body })
  }
}

const expiredListeners = new Set()

/** Runs the callback whenever a logged-in request is refused. Returns an unsubscribe function. */
export function onSessionExpired(callback) {
  expiredListeners.add(callback)
  return () => expiredListeners.delete(callback)
}

/** Calls the API and turns every failure into an ApiError with a readable message. */
export async function request(path, { method = 'GET', body, signal } = {}) {
  const isFile = body instanceof Blob
  let response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      signal,
      credentials: 'include',
      headers: body === undefined ? undefined : { 'Content-Type': isFile ? body.type || 'application/octet-stream' : 'application/json' },
      body: body === undefined || isFile ? body : JSON.stringify(body),
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError('Cannot reach the server. Check that it is running and try again.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/auth/')) expiredListeners.forEach((callback) => callback())
    throw new ApiError(data?.error?.message ?? 'The server could not complete the request.', {
      status: response.status,
      code: data?.error?.code ?? 'http_error',
      details: data?.error?.details,
      body: data,
    })
  }
  if (response.status !== 204 && data === null) throw new ApiError('The server sent an unexpected response.', { status: response.status, code: 'bad_response' })
  return data
}
