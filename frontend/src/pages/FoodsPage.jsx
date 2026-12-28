import { useSearchParams, useNavigate } from 'react-router-dom'
import Button from '../components/common/Button'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import BarcodeLookup from '../components/food/BarcodeLookup'
import FoodCard from '../components/food/FoodCard'
import FoodSearch from '../components/food/FoodSearch'
import useRequest from '../hooks/useRequest'
import { getFoodMeta, listFoods } from '../services/foods'
import { categories } from '../utils/foods'

const pillClass = 'min-h-11 shrink-0 rounded-full border border-cream/35 px-4 text-sm font-medium hover:bg-cream/10 aria-pressed:border-turmeric aria-pressed:bg-turmeric aria-pressed:text-forest'
const selectClass = 'min-h-12 rounded-full bg-cream px-5 text-base text-forest'

export default function FoodsPage() {
  const [params, setParams] = useSearchParams()
  const navigate = useNavigate()
  const read = (key) => params.get(key) ?? ''
  const page = Math.max(1, Number.parseInt(read('page'), 10) || 1)
  const filters = { q: read('q'), category: read('category'), diet: read('diet'), nutrient: read('nutrient'), suits_me: read('suits_me') === 'true', page }
  const set = (changes) => {
    const next = new URLSearchParams(params)
    next.delete('page')
    for (const [key, value] of Object.entries(changes)) value ? next.set(key, value) : next.delete(key)
    setParams(next, { preventScrollReset: true })
  }
  const meta = useRequest('meta', getFoodMeta)
  const { data, error, loading, retry } = useRequest(params.toString(), (signal) => listFoods(filters, signal))
  const sortNutrient = meta.data?.nutrients.find((n) => n.id === filters.nutrient)
  const pages = data ? Math.ceil(data.total / data.page_size) : 0

  if (meta.error) return <LoadError message={meta.error.message} onRetry={meta.retry} />
  return (
    <div className="mx-auto max-w-6xl">
      <title>Food explorer | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Food explorer</h1>
      <div className="mt-7"><FoodSearch label="Search in English or Indian names" initial={filters.q} onSearch={(q) => set({ q })} onPick={(f) => navigate(`/foods/${f.id}`)} /></div>
      <div role="group" aria-label="Category" className="mt-6 flex gap-2 overflow-x-auto pb-2 lg:flex-wrap">
        <button type="button" aria-pressed={!filters.category} onClick={() => set({ category: '' })} className={pillClass}>All</button>
        {Object.entries(categories).map(([id, [name]]) => <button key={id} type="button" aria-pressed={filters.category === id} onClick={() => set({ category: id })} className={pillClass}>{name}</button>)}
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <select aria-label="Diet" value={filters.diet} onChange={(e) => set({ diet: e.target.value })} className={selectClass}>
          <option value="">Any diet</option><option value="vegan">Vegan</option><option value="vegetarian">Vegetarian</option><option value="eggetarian">Eggetarian</option>
        </select>
        <select aria-label="Highest in" value={filters.nutrient} onChange={(e) => set({ nutrient: e.target.value })} className={selectClass}>
          <option value="">Sort by name</option>{meta.data?.nutrients.map((n) => <option key={n.id} value={n.id}>Highest in {n.label}</option>)}
        </select>
        <label className="flex min-h-12 cursor-pointer items-center gap-3 rounded-full border border-cream/40 px-5 has-focus-visible:outline-3"><input type="checkbox" checked={filters.suits_me} onChange={(e) => set({ suits_me: e.target.checked ? 'true' : '' })} className="size-5 accent-turmeric" />Only foods that suit me</label>
      </div>
      {error ? <div className="mt-8"><LoadError message={error.message} onRetry={retry} /></div> : !data ? <Loader label="Loading foods" /> : (
        <section aria-label="Results" aria-busy={loading} className={`mt-8 transition-opacity ${loading ? 'opacity-60' : ''}`}>
          <h2 className="sr-only">Results</h2>
          <p role="status">{data.total === 1 ? '1 food' : `${data.total} foods`}{data.corrected_to && ` for "${data.corrected_to}"`}</p>
          {data.items.length > 0
            ? <ul className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-3">{data.items.map((food) => <FoodCard key={food.id} food={food} sortNutrient={sortNutrient} />)}</ul>
            : (
              <div className="glass mt-4 rounded-card p-8">
                <h2 className="text-2xl">{filters.category === 'packaged' ? 'No packets looked up yet' : 'Nothing matches'}</h2>
                <p className="mt-2 text-cream/80">{filters.category === 'packaged' ? 'Use the barcode box below to add one.' : 'Try another spelling or remove a filter. We leave out foods we have no reliable data for, such as ragi and poha.'}</p>
                <Button variant="outline" onClick={() => setParams({})} className="mt-5">Clear all filters</Button>
              </div>
            )}
          {pages > 1 && (
            <nav aria-label="Pages" className="mt-6 flex items-center justify-center gap-4">
              <Button variant="outline" disabled={page <= 1} onClick={() => set({ page: String(page - 1) })} className="disabled:opacity-40">Previous</Button>
              <span>Page {page} of {pages}</span>
              <Button variant="outline" disabled={page >= pages} onClick={() => set({ page: String(page + 1) })} className="disabled:opacity-40">Next</Button>
            </nav>
          )}
        </section>
      )}
      <BarcodeLookup />
    </div>
  )
}
