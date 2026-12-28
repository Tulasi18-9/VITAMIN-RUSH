import { Link } from 'react-router-dom'
import AuthForm from '../components/auth/AuthForm'
import { useAuth } from '../context/AuthContext'
import { registerSchema } from '../utils/schemas'

export default function RegisterPage() {
  const { register } = useAuth()
  return (
    <>
      <title>Create your account | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Create your account</h1>
      <p className="mt-3">Already have one? <Link to="/login" className="font-semibold underline underline-offset-4">Log in</Link></p>
      <AuthForm fields={['full_name', 'email', 'password']} schema={registerSchema} submitLabel="Create account" onSubmit={register} passwordHint="At least 10 characters. A few random words work well." passwordAutoComplete="new-password" />
      <p className="mt-5 text-sm">Your answers stay private to your account. Read <Link to="/privacy" className="font-semibold underline underline-offset-4">how we handle your data</Link>.</p>
    </>
  )
}
