import { Link } from 'react-router-dom'
import useRequest from '../../hooks/useRequest'
import { getReportFoods } from '../../services/reports'
import Button from '../common/Button'
import LoadError from '../common/LoadError'
import Loader from '../common/Loader'
import FoodImage from '../food/FoodImage'
import AddToPlan from './AddToPlan'
import PlanFromReport from './PlanFromReport'

function Group({ group, needsDiet }) {
  const title = `eat-${group.id}`
  return (
    <section aria-labelledby={title} className="mt-8">
      <h3 id={title} className="text-2xl">{group.title}</h3>
      <p className="mt-1 text-cream/80">Because {group.because.join(', and ')}.</p>
      <ul className="mt-4 max-w-3xl list-disc space-y-1 pl-5">{group.tips.map((tip) => <li key={tip}>{tip}</li>)}</ul>
      <p className="mt-3 text-sm text-cream/80">Read more: <a href={group.source.url} target="_blank" rel="noreferrer" className="font-semibold underline underline-offset-4">{group.source.name}</a></p>
      {!needsDiet && group.items.length === 0 && <p className="glass mt-5 rounded-card p-6">None of our foods are a good match with your diet, allergies, budget and the other results on this report. That does not mean none exist. Ask your doctor or a dietitian.</p>}
      <ul className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {group.items.map(({ food, reason }) => (
          <li key={food.id} className="glass flex flex-col rounded-card p-6">
            <div className="flex items-center gap-4"><FoodImage food={food} className="size-14" /><h4 className="text-xl"><Link to={`/foods/${food.id}`} className="underline-offset-4 hover:underline">{food.name}</Link></h4></div>
            <p className="mt-4">{reason}</p>
            <AddToPlan food={food} />
          </li>
        ))}
      </ul>
      {group.nutrient && group.items.length > 0 && <p className="mt-4"><Link to={`/foods?nutrient=${group.nutrient}&suits_me=true`} className="font-semibold underline underline-offset-4">See more {group.title.toLowerCase().replace(/ [bd](?=\d|$)/, (s) => s.toUpperCase())}</Link></p>}
    </section>
  )
}

/** Food ideas for a checked report. Mount it again after the numbers change. */
export default function WhatToEat({ reportId }) {
  const { data, error, retry } = useRequest(`foods-${reportId}`, (signal) => getReportFoods(reportId, signal))
  return (
    <section aria-labelledby="what-to-eat" className="mt-12">
      <h2 id="what-to-eat" className="text-3xl">What to eat after this report</h2>
      {error ? <div className="mt-5"><LoadError message={error.message} onRetry={retry} /></div> : !data ? <Loader label="Finding foods for this report" /> : (
        <>
          {data.held.map((text) => <p key={text} className="mt-5 max-w-3xl rounded-card border border-saffron/60 p-6 text-saffron">{text}</p>)}
          {data.needs_diet && data.groups.length > 0 && <div className="mt-5 max-w-xl rounded-card bg-cream p-8 text-forest"><h3 className="text-2xl">Tell us your diet to see foods</h3><p className="mt-2">We do not suggest foods until we know what you eat and avoid.</p><Button to="/profile" variant="dark" className="mt-5">Complete profile</Button></div>}
          {data.can_plan && <PlanFromReport reportId={reportId} />}
          {data.groups.map((group) => <Group key={group.id} group={group} needsDiet={data.needs_diet} />)}
          {data.groups.length === 0 && data.held.length === 0 && data.no_ideas.length === 0 && <p className="mt-3 max-w-3xl text-lg text-cream/80">{data.no_range.length > 0 ? 'We have no food ideas yet, because nothing is outside a range we know.' : 'Nothing is outside the printed range, so this report does not call for a change.'} You can still see <Link to="/for-you" className="font-semibold underline underline-offset-4">foods for your goals</Link>.</p>}
          {data.no_ideas.length > 0 && <p className="mt-6 max-w-3xl">Ask your doctor about {data.no_ideas.join(', ')}. The result is outside the printed range, but food ideas from us would not be a safe guide.</p>}
          {data.no_range.length > 0 && <p className="mt-6 max-w-3xl">No range was found for {data.no_range.join(', ')}, so we cannot say if food ideas fit. If your report prints a range, choose "Change the numbers" and add it.</p>}
          <ul className="mt-8 max-w-3xl space-y-1 text-sm text-cream/80">{data.notes.map((n) => <li key={n}>{n}</li>)}</ul>
        </>
      )}
    </section>
  )
}
