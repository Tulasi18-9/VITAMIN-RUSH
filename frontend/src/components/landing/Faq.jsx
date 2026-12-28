import { Plus } from 'lucide-react'
import Button from '../common/Button'

const faqs = [
  ['Can Vitamin Rush tell me if I have a deficiency?', 'No. It explains the values printed on a report in plain language. Only a qualified healthcare professional can interpret them for you.'],
  ['Which diets will it support?', 'Vegetarian, eggetarian, vegan and non-vegetarian, along with your allergies, restrictions and food budget.'],
  ['What will happen to a report I upload?', 'The plan is to read the values, save them privately to your account and delete the original file. Uploads open in Phase 4, once accounts are in place.'],
  ['Where will the nutrition values come from?', 'USDA FoodData Central, Open Food Facts and a curated Indian food dataset. Missing values will be shown as missing, never as zero.'],
  ['What can I use today?', 'You can explore the nutrient guide on this page and preview the dashboard. Accounts come next, in Phase 2.'],
]

export default function Faq() {
  return (
    <section id="faq" className="bg-cream py-20 text-forest sm:py-28">
      <div className="container-page grid gap-10 lg:grid-cols-[1fr_1.6fr]">
        <div>
          <h2 className="text-4xl sm:text-5xl">Good questions</h2>
          <Button to="/dashboard" variant="dark" className="mt-8">Preview the dashboard</Button>
        </div>
        <div className="border-t-2 border-forest">
          {faqs.map(([question, answer]) => (
            <details key={question} className="group border-b border-forest/30">
              <summary className="flex min-h-16 list-none items-center justify-between gap-4 py-4 font-display text-lg font-semibold [&::-webkit-details-marker]:hidden">
                {question}<Plus aria-hidden="true" className="size-6 shrink-0 transition-transform group-open:rotate-45" />
              </summary>
              <p className="max-w-2xl pb-6">{answer}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  )
}
