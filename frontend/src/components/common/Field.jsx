import { useId } from 'react'

const inputClass = 'min-h-12 w-full rounded-2xl border-2 border-forest/60 bg-white px-4 text-base text-forest placeholder:text-forest/60 aria-invalid:border-beet'

export function FieldError({ id, children }) {
  return children ? <p id={id} className="mt-1.5 text-sm font-semibold text-beet">{children}</p> : null
}

/** Labelled input for light surfaces. Extra props go to the input, so register() can be spread in. */
export default function Field({ label, hint, error, trailing, ...props }) {
  const id = useId()
  const described = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block font-semibold">{label}</label>
      <div className="relative">
        <input id={id} className={`${inputClass} ${trailing ? 'pr-14' : ''}`} aria-invalid={Boolean(error)} aria-describedby={described} {...props} />
        {trailing}
      </div>
      {hint && <p id={`${id}-hint`} className="mt-1.5 text-sm">{hint}</p>}
      <FieldError id={`${id}-error`}>{error}</FieldError>
    </div>
  )
}
