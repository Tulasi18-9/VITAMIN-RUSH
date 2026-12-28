import { Search } from 'lucide-react'
import { useEffect, useId, useState } from 'react'
import { suggestFoods } from '../../services/foods'

/** Search box with suggestions. onPick gets a suggestion; onSearch (optional) gets the typed text. */
export default function FoodSearch({ label, initial = '', onPick, onSearch }) {
  const id = useId()
  const [text, setText] = useState(initial)
  const [typed, setTyped] = useState(false)
  const [items, setItems] = useState([])
  const [active, setActive] = useState(-1)
  const open = typed && items.length > 0

  useEffect(() => { setText(initial); setTyped(false) }, [initial])
  useEffect(() => {
    if (!typed || !text.trim()) { setItems([]); return undefined }
    const controller = new AbortController()
    const timer = setTimeout(() => {
      // Suggestions are a convenience. If they fail, searching still works.
      suggestFoods(text, controller.signal).then((found) => { setItems(found); setActive(-1) }).catch(() => {})
    }, 180)
    return () => { clearTimeout(timer); controller.abort() }
  }, [text, typed])

  function pick(item) {
    setTyped(false)
    setItems([])
    setText(onSearch ? text : '')
    onPick(item)
  }
  function submit(event) {
    event.preventDefault()
    if (open && active >= 0) return pick(items[active])
    if (!onSearch) return items[0] && pick(items[0])
    setTyped(false)
    onSearch(text.trim())
  }
  function onKeyDown(event) {
    if (event.key === 'Escape') setTyped(false)
    if (!open || !['ArrowDown', 'ArrowUp'].includes(event.key)) return
    event.preventDefault()
    setActive((active + (event.key === 'ArrowDown' ? 1 : -1) + items.length + (active < 0 && event.key === 'ArrowUp' ? 1 : 0)) % items.length)
  }

  return (
    <form role="search" onSubmit={submit} onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setTyped(false)} className="relative max-w-2xl">
      <label htmlFor={id} className="mb-2 block font-semibold">{label}</label>
      <div className="relative">
        <Search aria-hidden="true" className="absolute top-1/2 left-5 size-5 -translate-y-1/2 text-forest" />
        <input
          id={id} role="combobox" aria-expanded={open} aria-controls={`${id}-list`} aria-autocomplete="list" aria-activedescendant={open && active >= 0 ? `${id}-${active}` : undefined}
          value={text} maxLength={60} autoComplete="off" placeholder="Try palak, rajma or guava" onKeyDown={onKeyDown}
          onChange={(e) => { setText(e.target.value); setTyped(true) }}
          className="min-h-14 w-full rounded-full bg-cream pr-28 pl-13 text-base text-forest placeholder:text-forest/70"
        />
        <button type="submit" className="absolute top-1.5 right-1.5 min-h-11 rounded-full bg-turmeric px-5 font-semibold text-forest hover:bg-saffron">{onSearch ? 'Search' : 'Choose'}</button>
      </div>
      <ul id={`${id}-list`} role="listbox" aria-label="Suggestions" hidden={!open} className="absolute inset-x-0 top-full z-30 mt-2 max-h-80 overflow-y-auto rounded-3xl bg-cream p-2 text-forest shadow-2xl">
        {items.map((item, i) => (
          <li key={item.id} id={`${id}-${i}`} role="option" aria-selected={i === active} onPointerDown={(e) => e.preventDefault()} onClick={() => pick(item)} className="flex min-h-11 cursor-pointer items-center gap-2 rounded-2xl px-4 hover:bg-saffron aria-selected:bg-saffron">
            {item.name}{item.matched !== item.name && <span className="text-sm">({item.matched})</span>}
          </li>
        ))}
      </ul>
    </form>
  )
}
