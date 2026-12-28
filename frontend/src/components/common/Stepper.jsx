import { ChevronLeft, ChevronRight } from 'lucide-react'

const button = 'grid size-11 place-items-center rounded-full border border-cream/40 hover:bg-cream/10 disabled:opacity-40'

/** Earlier and later buttons around a name, for days and weeks. */
export default function Stepper({ name, unit, onEarlier, onLater, canGoEarlier, canGoLater }) {
  return (
    <div className="flex items-center gap-3">
      <button type="button" aria-label={`Earlier ${unit}`} disabled={!canGoEarlier} onClick={onEarlier} className={button}><ChevronLeft aria-hidden="true" className="size-5" /></button>
      <p aria-live="polite" className="min-w-36 text-center font-display text-lg font-semibold">{name}</p>
      <button type="button" aria-label={`Later ${unit}`} disabled={!canGoLater} onClick={onLater} className={button}><ChevronRight aria-hidden="true" className="size-5" /></button>
    </div>
  )
}
