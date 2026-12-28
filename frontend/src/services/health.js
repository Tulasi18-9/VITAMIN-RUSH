import { request } from './api'

/** Returns readiness. A 503 with a readiness body is an answer, not a failure. */
export async function getReadiness(signal) {
  try {
    return await request('/health/ready', { signal })
  } catch (error) {
    if (error.status === 503 && error.body?.database) return error.body
    throw error
  }
}
