export default function Loader({ label = 'Loading' }) {
  return (
    <div role="status" className="grid min-h-dvh place-items-center">
      <span className="size-14 animate-spin rounded-full border-4 border-leaf/25 border-t-turmeric" />
      <span className="sr-only">{label}</span>
    </div>
  )
}
