import { request } from './api'
import { toQuery } from './foods'

/** Every change returns the whole updated day. */
export const getDay = (date, signal) => request(`/tracking/day${toQuery({ date })}`, { signal })
export const logFoods = (date, slot, items) => request('/tracking/meals', { method: 'POST', body: { date, slot, items } })
export const changePortion = (id, grams) => request(`/tracking/meals/${id}`, { method: 'PATCH', body: { grams } })
export const removeFood = (id) => request(`/tracking/meals/${id}`, { method: 'DELETE' })
export const logWater = (date, ml) => request('/tracking/water', { method: 'POST', body: { date, ml } })
export const removeWater = (id) => request(`/tracking/water/${id}`, { method: 'DELETE' })
export const tickHabit = (date, habit, done) => request('/tracking/habits', { method: 'PUT', body: { date, habit, done } })
export const setWaterGoal = (ml) => request('/tracking/goals', { method: 'PUT', body: { water_ml: ml } })
export const getAnalytics = (weekStart, today, signal) => request(`/analytics/weekly${toQuery({ week_start: weekStart, today })}`, { signal })
