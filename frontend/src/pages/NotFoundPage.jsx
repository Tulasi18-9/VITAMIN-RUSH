import Button from '../components/common/Button'

export default function NotFoundPage() {
  return (
    <section className="container-page grid min-h-[70dvh] place-content-center justify-items-center gap-5 py-20 text-center">
      <title>Page not found | Vitamin Rush</title>
      <h1 className="text-5xl">This plate is empty</h1>
      <p className="text-lg text-cream/80">We could not find the page you were looking for.</p>
      <Button to="/">Back to home</Button>
    </section>
  )
}
