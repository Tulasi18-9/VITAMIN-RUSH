import { Link } from 'react-router-dom'
import Button from '../components/common/Button'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import FoodImage from '../components/food/FoodImage'
import useRequest from '../hooks/useRequest'
import { getFoodMeta, getRecommendations } from '../services/foods'
import { formatAmount } from '../utils/foods'

export default function ForYouPage() {
  const meta = useRequest('meta', getFoodMeta)
  const { data, error, retry } = useRequest('recommendations', getRecommendations)
  if (error || meta.error) return <LoadError message={(error ?? meta.error).message} onRetry={() => { retry(); meta.retry() }} />
  if (!data || !meta.data) return <Loader label="Finding foods for you" />
  const nutrient = (id) => meta.data.nutrients.find((n) => n.id === id)
  return (
    <div className="mx-auto max-w-6xl">
      <title>For you | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Foods for you</h1>
      {data.needs_diet ? (
        <section className="mt-8 max-w-xl rounded-card bg-cream p-8 text-forest"><h2 className="text-2xl">First, tell us your diet</h2><p className="mt-2">We do not suggest foods until we know what you eat and avoid.</p><Button to="/profile" variant="dark" className="mt-5">Complete profile</Button></section>
      ) : (
        <>
          <p className="mt-3 max-w-2xl text-lg text-cream/80">Chosen from your diet, allergies, restrictions, goals and budget. <Link to="/profile" className="font-semibold underline underline-offset-4">Change them</Link></p>
          {data.groups.map((group) => (
            <section key={group.goal} aria-labelledby={`goal-${group.goal}`} className="mt-12">
              <h2 id={`goal-${group.goal}`} className="text-3xl">{group.title}</h2>
              <p className="mt-2 text-cream/80">{group.tip}</p>
              {group.items.length === 0 && <p className="glass mt-5 rounded-card p-6">None of our foods are a good match with your current diet, allergies and budget. That does not mean none exist.</p>}
              <ul className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {group.items.map(({ food, reason, highlights, alternatives }) => (
                  <li key={food.id} className="glass flex flex-col rounded-card p-6">
                    <div className="flex items-center gap-4"><FoodImage food={food} className="size-14" /><h3 className="text-xl"><Link to={`/foods/${food.id}`} className="underline-offset-4 hover:underline">{food.name}</Link></h3></div>
                    <p className="mt-4">{reason}</p>
                    <ul aria-label="Good source of" className="mt-4 mb-5 flex flex-wrap gap-2">{highlights.map((h) => <li key={h.nutrient} className="rounded-full bg-leaf px-3 py-1 text-sm font-medium text-forest">{nutrient(h.nutrient).label} {formatAmount(h.amount, nutrient(h.nutrient).unit)}</li>)}</ul>
                    <p className="mt-auto border-t border-cream/15 pt-4 text-sm">{alternatives.length > 0 ? <>Or try {alternatives.map((a, i) => <span key={a.id}>{i > 0 && ' or '}<Link to={`/foods/${a.id}`} className="font-semibold underline underline-offset-4">{a.name}</Link></span>)}</> : 'No close alternative at this cost'}</p>
                  </li>
                ))}
              </ul>
            </section>
          ))}
          <ul className="mt-12 max-w-3xl space-y-1 text-sm text-cream/80">{[...data.notes, meta.data.daily_value_note, 'These are food ideas, not medical advice.'].map((n) => <li key={n}>{n}</li>)}</ul>
        </>
      )}
    </div>
  )
}
