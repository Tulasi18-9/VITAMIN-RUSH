import Button from './Button'

export default function LoadError({ message, onRetry }) {
  return (
    <div role="alert" className="glass grid max-w-lg justify-items-start gap-5 rounded-card p-8">
      <div><h1 className="text-3xl">We could not load this</h1><p className="mt-2">{message}</p></div>
      <Button onClick={onRetry}>Try again</Button>
    </div>
  )
}
