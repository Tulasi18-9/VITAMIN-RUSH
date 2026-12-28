import { FieldError } from './Field'

/** Pill-shaped radio buttons or checkboxes that stay real inputs for keyboards and screen readers. */
export default function ChoiceGroup({ legend, hint, name, options, value, onChange, multiple = false, error }) {
  const isOn = (option) => (multiple ? value.includes(option) : value === option)
  const pick = (option) => onChange(multiple ? (isOn(option) ? value.filter((v) => v !== option) : [...value, option]) : option)
  return (
    <fieldset>
      <legend className="font-semibold">{legend}</legend>
      {hint && <p className="mt-1 text-sm">{hint}</p>}
      <div className="mt-3 flex flex-wrap gap-2">
        {options.map(([option, label]) => (
          <label key={option} className="flex min-h-12 cursor-pointer items-center rounded-full border-2 border-forest/60 bg-white px-5 font-medium transition-colors hover:bg-saffron has-checked:border-forest has-checked:bg-forest has-checked:text-cream has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-forest">
            <input type={multiple ? 'checkbox' : 'radio'} name={name} value={option} checked={isOn(option)} onChange={() => pick(option)} className="sr-only" />{label}
          </label>
        ))}
      </div>
      <FieldError>{error}</FieldError>
    </fieldset>
  )
}
