import { request } from './api'

/** Builds a query string, leaving out empty values and repeating lists. */
export function toQuery(params) {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === '' || value === null || value === undefined || value === false) continue
    for (const item of [value].flat()) query.append(key, item)
  }
  const text = query.toString()
  return text && `?${text}`
}

export const listFoods = (params, signal) => request(`/foods${toQuery(params)}`, { signal })
export const suggestFoods = (q, signal) => request(`/foods/suggestions${toQuery({ q })}`, { signal })
export const getFood = (id, signal) => request(`/foods/${encodeURIComponent(id)}`, { signal })
export const getSwaps = (id, params, signal) => request(`/foods/${encodeURIComponent(id)}/swaps${toQuery(params)}`, { signal })
export const compareFoods = (ids, signal) => request(`/foods/compare${toQuery({ ids })}`, { signal })
export const findBarcode = (code) => request(`/foods/barcode/${encodeURIComponent(code)}`)
export const getRecommendations = (signal) => request('/recommendations', { signal })

let meta
/** Nutrient names and units never change while the app is open, so ask once. */
export function getFoodMeta() {
  meta ??= request('/foods/meta').catch((error) => { meta = undefined; throw error })
  return meta
}
