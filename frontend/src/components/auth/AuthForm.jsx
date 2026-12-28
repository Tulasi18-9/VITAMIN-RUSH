import { zodResolver } from '@hookform/resolvers/zod'
import { Eye, EyeOff } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { applyServerErrors } from '../../utils/schemas'
import Button from '../common/Button'
import Field from '../common/Field'

const fieldProps = {
  full_name: { label: 'Your name', autoComplete: 'name' },
  email: { label: 'Email', type: 'email', autoComplete: 'email' },
  password: { label: 'Password' },
}

/** Shared by login and registration. `fields` decides which inputs appear. */
export default function AuthForm({ fields, schema, submitLabel, onSubmit, passwordHint, passwordAutoComplete }) {
  const [show, setShow] = useState(false)
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(schema),
    defaultValues: Object.fromEntries(fields.map((f) => [f, ''])),
  })
  const submit = handleSubmit(async (values) => {
    try {
      await onSubmit(values)
    } catch (error) {
      setError('root', { message: applyServerErrors(error, setError, fields) })
    }
  })
  const toggle = (
    <button type="button" onClick={() => setShow(!show)} aria-label={show ? 'Hide password' : 'Show password'} className="absolute inset-y-0 right-1 my-auto grid size-11 place-items-center rounded-xl">
      {show ? <EyeOff aria-hidden="true" className="size-5" /> : <Eye aria-hidden="true" className="size-5" />}
    </button>
  )
  return (
    <form noValidate onSubmit={submit} className="mt-8 space-y-5">
      {errors.root && <p role="alert" className="rounded-2xl border-2 border-beet bg-white p-4 font-medium text-beet">{errors.root.message}</p>}
      {fields.map((name) => (
        <Field
          key={name}
          {...fieldProps[name]}
          {...(name === 'password' && { type: show ? 'text' : 'password', hint: passwordHint, autoComplete: passwordAutoComplete, trailing: toggle })}
          error={errors[name]?.message}
          {...register(name)}
        />
      ))}
      <Button type="submit" disabled={isSubmitting} className="w-full disabled:opacity-60">{isSubmitting ? 'One moment' : submitLabel}</Button>
    </form>
  )
}
