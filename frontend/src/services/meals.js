import { request } from './api'
import { toQuery } from './foods'

export const getWeek = (weekStart, signal) => request(`/meals/weekly${toQuery({ week_start: weekStart })}`, { signal })
/** Makes a new plan, which follows a checked report when one is given. */
export const generateWeek = (weekStart, reportId) => request('/meals/generate', { method: 'POST', body: { week_start: weekStart, ...(reportId && { report_id: reportId }) } })
export const replaceMeal = (planId, day, slot) => request('/meals/replace', { method: 'POST', body: { plan_id: planId, day, slot } })
export const addFood = (body) => request('/meals/items', { method: 'POST', body })
export const changeFood = (itemId, foodId) => request(`/meals/items/${itemId}`, { method: 'PUT', body: { food_id: foodId } })
export const addGrocery = (planId, name) => request('/grocery', { method: 'POST', body: { plan_id: planId, name } })
export const tickGrocery = (id, bought) => request(`/grocery/${id}`, { method: 'PATCH', body: { bought } })
export const deleteGrocery = (id) => request(`/grocery/${id}`, { method: 'DELETE' })
