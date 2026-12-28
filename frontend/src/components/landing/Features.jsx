import { modules } from '../../utils/modules'
import Reveal from '../common/Reveal'

const look = {
  reports: 'lg:col-span-2 bg-curry',
  swap: 'lg:col-span-2 bg-turmeric text-forest',
  planner: 'lg:col-span-2 bg-leaf text-forest',
  foryou: 'bg-saffron text-forest',
  profile: 'glass sm:max-lg:col-span-2',
}

export default function Features() {
  return (
    <section id="features" className="py-20 sm:py-28">
      <div className="container-page">
        <h2 className="max-w-2xl text-4xl sm:text-5xl">Everything between the lab and the kitchen</h2>
        <p className="mt-4 max-w-2xl text-lg text-cream/80">We are building Vitamin Rush in phases. Each feature shows the phase it arrives in.</p>
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {modules.map(({ id, name, icon: Icon, text, phase, path }, i) => (
            <Reveal key={id} delay={(i % 4) * 0.06} className={`flex min-h-64 flex-col rounded-card p-7 ${look[id] ?? 'glass'}`}>
              <div className="flex items-start justify-between">
                <Icon aria-hidden="true" className="size-9" strokeWidth={1.7} />
                {!path && <span className="rounded-full border border-current px-3 py-1 text-sm">Phase {phase}</span>}
              </div>
              <h3 className="mt-auto pt-8 text-2xl">{name}</h3>
              <p className="mt-2">{text}</p>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  )
}
