import { createContext, useContext, useMemo, useState } from 'react'

const CompareContext = createContext(null)
export const MAX_COMPARE = 4

/** Foods picked for comparison while moving around the app. */
export function CompareProvider({ children }) {
  const [picked, setPicked] = useState([])
  const value = useMemo(() => ({
    picked,
    toggle: ({ id, name }) => setPicked((list) => (list.some((f) => f.id === id) ? list.filter((f) => f.id !== id) : list.length < MAX_COMPARE ? [...list, { id, name }] : list)),
    clear: () => setPicked([]),
  }), [picked])
  return <CompareContext.Provider value={value}>{children}</CompareContext.Provider>
}

export const useCompare = () => useContext(CompareContext)
