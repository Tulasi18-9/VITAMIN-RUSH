import { useLocation } from 'react-router-dom'
import { useCompare } from '../../context/CompareContext'
import Button from '../common/Button'

export default function CompareTray() {
  const { picked, clear } = useCompare()
  const { pathname } = useLocation()
  if (!picked.length || !pathname.startsWith('/foods')) return null
  return (
    <aside aria-label="Foods to compare" className="sticky bottom-3 z-20 mx-auto mt-6 flex max-w-4xl flex-wrap items-center justify-between gap-3 rounded-[2rem] border border-cream/25 bg-forest p-3 pl-6">
      <p role="status" className="min-w-0 flex-1 basis-52">{picked.map((f) => f.name).join(', ')}{picked.length === 1 && '. Pick one more to compare.'}</p>
      <div className="flex gap-2">
        <button type="button" onClick={clear} className="min-h-12 rounded-full px-4 font-semibold hover:bg-cream/10">Clear</button>
        {picked.length > 1 && <Button to={`/compare?${picked.map((f) => `ids=${f.id}`).join('&')}`}>Compare {picked.length}</Button>}
      </div>
    </aside>
  )
}
