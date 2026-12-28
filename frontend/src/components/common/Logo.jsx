import { Link } from 'react-router-dom'

export default function Logo() {
  return (
    <Link to="/" className="flex min-h-11 items-center gap-2.5 font-display text-lg font-bold tracking-tight" aria-label="Vitamin Rush home">
      <svg viewBox="0 0 32 32" className="size-8" aria-hidden="true">
        <path d="M5 8l11 19L27 8" fill="none" stroke="var(--color-turmeric)" strokeWidth="5.5" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M16 14c0-6 3-9 9-9 0 6-3 9-9 9z" fill="var(--color-leaf)" />
      </svg>
      Vitamin Rush
    </Link>
  )
}
