import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router-dom'
import { changePassword, deleteAccount } from '../../services/auth'
import { applyServerErrors, passwordSchema } from '../../utils/schemas'
import Button from '../common/Button'
import Field from '../common/Field'

function PasswordForm() {
  const [saved, setSaved] = useState(false)
  const { register, handleSubmit, reset, setError, formState: { errors, isSubmitting } } = useForm({ resolver: zodResolver(passwordSchema), defaultValues: { current_password: '', new_password: '' } })
  const submit = handleSubmit(async (values) => {
    setSaved(false)
    try {
      await changePassword(values)
      reset()
      setSaved(true)
    } catch (error) {
      if (error.status === 403) setError('current_password', { message: error.message })
      else setError('root', { message: applyServerErrors(error, setError, Object.keys(values)) })
    }
  })
  return (
    <form noValidate onSubmit={submit} className="space-y-5">
      <h3 className="text-xl">Change your password</h3>
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="Current password" type="password" autoComplete="current-password" error={errors.current_password?.message} {...register('current_password')} />
        <Field label="New password" type="password" autoComplete="new-password" hint="At least 10 characters" error={errors.new_password?.message} {...register('new_password')} />
      </div>
      {errors.root && <p role="alert" className="font-semibold text-beet">{errors.root.message}</p>}
      <div className="flex flex-wrap items-center gap-4"><Button type="submit" variant="dark" disabled={isSubmitting}>{isSubmitting ? 'Saving' : 'Change password'}</Button><p role="status">{saved && 'Password changed. Your other devices are logged out.'}</p></div>
    </form>
  )
}

function DeleteAccount() {
  const [asking, setAsking] = useState(false)
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function remove(event) {
    event.preventDefault()
    if (!password) return setError('Enter your password')
    setBusy(true)
    setError('')
    try {
      await deleteAccount({ password })
      window.location.replace('/') // a full page load also clears their data from memory
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }
  return (
    <div className="border-t border-forest/20 pt-7">
      <h3 className="text-xl">Delete your account</h3>
      <p className="mt-2">This removes your profile, reports, meal plans, chats and logs. It cannot be undone.</p>
      {!asking ? <Button variant="outline" className="mt-4" onClick={() => setAsking(true)}>Delete my account</Button> : (
        <form noValidate onSubmit={remove} className="mt-4 max-w-sm space-y-4">
          <Field label="Enter your password to confirm" type="password" autoComplete="current-password" autoFocus value={password} onChange={(e) => setPassword(e.target.value)} error={error} />
          <div className="flex flex-wrap gap-3"><Button type="submit" disabled={busy} className="bg-beet! text-cream shadow-none">{busy ? 'Deleting' : 'Delete everything'}</Button><Button variant="outline" onClick={() => { setAsking(false); setPassword(''); setError('') }}>Keep my account</Button></div>
        </form>
      )}
    </div>
  )
}

export default function AccountSection({ email }) {
  return (
    <section aria-labelledby="account" className="mt-10 space-y-7 rounded-card bg-cream p-6 text-forest sm:p-8">
      <div><h2 id="account" className="text-2xl">Your account</h2><p className="mt-2">Signed in as {email}. Read <Link to="/privacy" className="font-semibold underline underline-offset-4">how we handle your data</Link>.</p></div>
      <PasswordForm />
      <DeleteAccount />
    </section>
  )
}
