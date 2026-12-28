/** Flat illustration shown while 3D loads, and instead of it where WebGL is unavailable. */
export default function HeroFallback() {
  return (
    <svg viewBox="0 0 440 440" className="size-full" aria-hidden="true">
      <path d="M300 120Q330 20 430 30 420 140 318 150Z" fill="var(--color-leaf)" />
      <path d="M116 312Q16 304 18 400 124 410 154 330Z" fill="var(--color-leaf)" />
      <circle cx="220" cy="220" r="160" fill="var(--color-turmeric)" />
      <circle cx="220" cy="220" r="144" fill="var(--color-cream)" />
      {Array.from({ length: 9 }, (_, i) => (
        <path key={i} transform={`rotate(${i * 40} 220 220)`} d="M220 208L180 106Q220 76 260 106Z" fill="var(--color-saffron)" stroke="var(--color-turmeric)" strokeWidth="6" strokeLinejoin="round" />
      ))}
      <circle cx="384" cy="330" r="30" fill="var(--color-curry)" />
    </svg>
  )
}
