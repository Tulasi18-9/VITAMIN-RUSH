import { useInView, useReducedMotion } from 'framer-motion'
import { lazy, Suspense, useRef, useState } from 'react'
import ErrorBoundary from '../common/ErrorBoundary'
import HeroFallback from './HeroFallback'

const HeroScene = lazy(() => import('./HeroScene'))

function hasWebGL() {
  try {
    const gl = document.createElement('canvas').getContext('webgl2')
    gl?.getExtension('WEBGL_lose_context')?.loseContext()
    return Boolean(gl)
  } catch {
    return false
  }
}

/** Loads 3D separately, pauses it off screen, and falls back to the flat drawing. */
export default function HeroVisual() {
  const ref = useRef(null)
  const inView = useInView(ref)
  const reduced = useReducedMotion()
  const [supported] = useState(hasWebGL)
  return (
    <div ref={ref} role="img" aria-label="Citrus slices, leaves and berries floating together" className="relative mx-auto aspect-square w-full max-w-[36rem]">
      <div className="absolute inset-[12%] rounded-full bg-turmeric/25 blur-3xl" />
      <div className="absolute inset-0">
        {supported && !reduced
          ? <ErrorBoundary fallback={<HeroFallback />}><Suspense fallback={<HeroFallback />}><HeroScene active={inView} /></Suspense></ErrorBoundary>
          : <HeroFallback />}
      </div>
    </div>
  )
}
