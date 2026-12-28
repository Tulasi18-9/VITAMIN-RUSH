import { ArrowRight } from 'lucide-react'
import HeroVisual from '../components/3d/HeroVisual'
import StartButton from '../components/auth/StartButton'
import Button from '../components/common/Button'
import Faq from '../components/landing/Faq'
import Features from '../components/landing/Features'
import Journey from '../components/landing/Journey'
import NutrientExplorer from '../components/landing/NutrientExplorer'
import Trust from '../components/landing/Trust'

export default function LandingPage() {
  return (
    <>
      <title>Vitamin Rush: From Report to Plate</title>
      <section className="relative -mt-20 overflow-hidden bg-[radial-gradient(circle_at_75%_35%,var(--color-curry),transparent_55%)] pt-28 pb-16 lg:pt-32">
        <div className="container-page grid items-center gap-8 lg:grid-cols-[1.05fr_1fr]">
          <div>
            <h1 className="text-[clamp(2.1rem,10.4vw,3rem)] leading-[1.02] sm:text-6xl xl:text-7xl">
              <span className="block">Your Nutrition.</span> <span className="block">Your Intelligence.</span> <span className="block">Your Health.</span>
            </h1>
            <p className="mt-6 max-w-lg text-lg text-cream/85">From report to plate. Understand your nutrition, find foods that suit your life and build better everyday meals.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <StartButton><ArrowRight aria-hidden="true" className="size-5" /></StartButton>
              <Button to="/#features" variant="outline">Explore Features</Button>
            </div>
          </div>
          <HeroVisual />
        </div>
      </section>
      <Journey />
      <Features />
      <NutrientExplorer />
      <Trust />
      <Faq />
    </>
  )
}
