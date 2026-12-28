import { Outlet } from 'react-router-dom'
import HeroFallback from '../components/3d/HeroFallback'
import Logo from '../components/common/Logo'

export default function AuthLayout() {
  return (
    <div className="grid min-h-dvh lg:grid-cols-2">
      <header className="relative hidden flex-col justify-between overflow-hidden bg-[radial-gradient(circle_at_60%_55%,var(--color-curry),transparent_65%)] p-10 lg:flex">
        <Logo />
        <div className="mx-auto w-full max-w-md"><HeroFallback /></div>
        <p className="max-w-md font-display text-3xl font-semibold">From report to plate, made for how you eat.</p>
      </header>
      <main id="main" className="flex flex-col bg-cream px-5 py-6 text-forest sm:px-10">
        <div className="lg:hidden"><Logo /></div>
        <div className="m-auto w-full max-w-md py-10"><Outlet /></div>
      </main>
    </div>
  )
}
