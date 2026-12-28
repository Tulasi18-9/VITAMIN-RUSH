import { useSearchParams } from 'react-router-dom'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import FoodSearch from '../components/food/FoodSearch'
import SwapList from '../components/food/SwapList'
import useRequest from '../hooks/useRequest'
import { getFood, getFoodMeta } from '../services/foods'

export default function SwapPage() {
  const [params, setParams] = useSearchParams()
  const id = params.get('food')
  const meta = useRequest('meta', getFoodMeta)
  const food = useRequest(id, (signal) => getFood(id, signal))
  const failed = food.error ?? meta.error
  return (
    <div className="mx-auto max-w-6xl">
      <title>Nutrition Swap Engine | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Nutrition Swap Engine</h1>
      <p className="mt-3 max-w-2xl text-lg text-cream/80">Too costly, out of stock or not for you? Choose a food and see what gives you similar nutrients.</p>
      <div className="mt-7"><FoodSearch label="What do you want to swap?" onPick={(f) => setParams({ food: String(f.id) })} /></div>
      {failed ? <div className="mt-8"><LoadError message={failed.message} onRetry={() => { food.retry(); meta.retry() }} /></div>
        : id && (food.loading || !food.data || !meta.data) ? <Loader label="Loading food" />
          : id && <section aria-labelledby="swap-title" className="mt-10"><h2 id="swap-title" className="mb-5 text-3xl">Instead of {food.data.name}</h2><SwapList key={id} foodId={id} meta={meta.data} /></section>}
    </div>
  )
}
