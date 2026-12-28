import { Camera } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import Button from '../components/common/Button'
import FileDrop from '../components/common/FileDrop'
import LoadError from '../components/common/LoadError'
import { Conflict } from '../components/food/FoodCard'
import FoodImage from '../components/food/FoodImage'
import FoodSearch from '../components/food/FoodSearch'
import NutrientTable from '../components/food/NutrientTable'
import Portion from '../components/food/Portion'
import LogFood from '../components/tracking/LogFood'
import useRequest from '../hooks/useRequest'
import { getFood, getFoodMeta } from '../services/foods'
import { analyzePhoto } from '../services/scanner'

const TYPES = { 'image/jpeg': '.jpg,.jpeg', 'image/png': '.png', 'image/webp': '.webp' }

function Guesses({ result, onPick }) {
  if (!result.guesses.length) return <p>We could not recognise a dish in this photo. Search for it by name below.</p>
  return (
    <>
      <h2 className="text-2xl">{result.sure ? 'Is it one of these?' : 'We are not sure. Is it one of these?'}</h2>
      <ul className="mt-4 space-y-3">
        {result.guesses.map((g) => (
          <li key={g.label} className="glass rounded-3xl p-4">
            <p className="flex justify-between gap-3"><span className="font-semibold">{g.label}</span><span className="text-sm text-cream/75">Match score {Math.round(g.confidence * 100)}%</span></p>
            {g.foods.length === 0 ? <p className="mt-1 text-sm text-cream/75">We have no nutrition data for this dish.</p> : (
              <>{!g.exact && <p className="mt-1 text-sm text-cream/75">Closest food we have data for</p>}<div className="mt-3 flex flex-wrap gap-2">{g.foods.map((f) => <Button key={f.id} onClick={() => onPick(f)}>Yes, use {f.name}</Button>)}</div></>
            )}
          </li>
        ))}
      </ul>
    </>
  )
}

function Estimate({ food, meta }) {
  const [grams, setGrams] = useState(food.serving_grams)
  return (
    <section aria-labelledby="estimate" className="mt-10">
      <div className="flex items-center gap-4"><FoodImage food={food} className="size-16" /><h2 id="estimate" className="text-3xl"><Link to={`/foods/${food.id}`} className="underline-offset-4 hover:underline">{food.name}</Link></h2></div>
      {food.conflict && <Conflict className="mt-4 text-base">{food.conflict}</Conflict>}
      <div className="mt-5 mb-5"><Portion food={food} grams={grams} setGrams={setGrams} /></div>
      <div className="mb-5"><LogFood food={food} grams={grams} /></div>
      <NutrientTable food={food} grams={grams} meta={meta} />
      <p className="mt-4 max-w-3xl text-sm text-cream/80">This is an estimate for a typical recipe. We cannot measure your portion or see oil, sugar or hidden ingredients in a photo, so never use it to check for allergens. {meta.daily_value_note}{food.fortified.length > 0 && ' * Probably too high for food made in India.'}</p>
    </section>
  )
}

export default function ScannerPage() {
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState(null)
  const [food, setFood] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const controller = useRef(null)
  const meta = useRequest('meta', getFoodMeta)
  useEffect(() => () => controller.current?.abort(), [])
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])

  async function scan(file) {
    controller.current = new AbortController()
    setPreview(URL.createObjectURL(file))
    setResult(null)
    setFood(null)
    setBusy(true)
    try { setResult(await analyzePhoto(file, controller.current.signal)) } catch (e) { if (e.name === 'AbortError') return; setError(e.message) }
    setBusy(false)
  }
  async function pickByName({ id }) {
    setError('')
    try { setFood(await getFood(id)) } catch (e) { setError(e.message) }
  }
  if (meta.error) return <LoadError message={meta.error.message} onRetry={meta.retry} />
  return (
    <div className="mx-auto max-w-6xl">
      <title>Food scanner | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Food scanner</h1>
      <p className="mt-3 mb-8 max-w-2xl text-lg text-cream/80">Photograph one dish from close up. We suggest what it could be, and you decide. Photos are never saved.</p>
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <div>
          <FileDrop
            icon={Camera} title={preview ? 'Choose another photo' : 'Take or choose a photo'} hint="JPG, PNG or WebP, up to 10 MB" types={TYPES} typeError="Choose a JPG, PNG or WebP photo."
            busy={busy} busyTitle="Looking at your photo" busyHint="This takes a few seconds" error={error} onError={setError} onFile={scan} className={preview ? 'p-6' : 'p-8 sm:p-12'}
          />
          {preview && <img src={preview} alt="Your dish" className="mt-4 max-h-96 w-full rounded-card object-cover" />}
        </div>
        <div>
          <div aria-live="polite">{result && <Guesses result={result} onPick={setFood} />}</div>
          <div className={result ? 'mt-6' : ''}><FoodSearch label={result ? 'None of these? Search by name' : 'Or search by name'} onPick={pickByName} /></div>
        </div>
      </div>
      {food && meta.data && <Estimate key={food.id} food={food} meta={meta.data} />}
    </div>
  )
}
