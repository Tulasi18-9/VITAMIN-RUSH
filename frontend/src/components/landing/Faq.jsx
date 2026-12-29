import { Plus } from 'lucide-react'
import StartButton from '../auth/StartButton'

const faqs = [
  ['Can Vitamin Rush tell me if I have a deficiency?', 'No. It explains the values printed on a report in plain language. Only a qualified healthcare professional can interpret them for you.'],
  ['Which diets will it support?', 'Vegetarian, eggetarian, vegan and non-vegetarian, along with your allergies, restrictions and food budget.'],
  ['What will happen to a report I upload?', 'We read it in memory and never save the file. Only the results, the lines they came from and the date are saved to your account, and you can delete them at any time.'],
  ['Where do the nutrition values come from?', 'Foods and Indian dishes use USDA FoodData Central. Packaged products use Open Food Facts. Every food links to its source, and missing values are shown as missing, never as zero.'],
  ['What can I use today?', 'You can create an account, save your diet and allergies, read a lab report and see foods that go with it, search and compare foods, find swaps, plan a week of meals with a grocery list, ask the assistant food questions, identify a dish from a photo, and log your meals, water and habits to see your week in charts.'],
]

export default function Faq() {
  return (
    <section id="faq" className="bg-cream py-20 text-forest sm:py-28">
      <div className="container-page grid gap-10 lg:grid-cols-[1fr_1.6fr]">
        <div>
          <h2 className="text-4xl sm:text-5xl">Good questions</h2>
          <StartButton variant="dark" className="mt-8" />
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
