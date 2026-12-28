import { Link, useLocation } from 'react-router-dom'
import AuthForm from '../components/auth/AuthForm'
import { useAuth } from '../context/AuthContext'
import { loginSchema } from '../utils/schemas'

export default function LoginPage() {
  const { login } = useAuth()
  const { state } = useLocation()
  return (
    <>
      <title>Log in | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Welcome back</h1>
      <p className="mt-3">New here? <Link to="/register" state={state} className="font-semibold underline underline-offset-4">Create an account</Link></p>
      <AuthForm fields={['email', 'password']} schema={loginSchema} submitLabel="Log in" onSubmit={login} passwordAutoComplete="current-password" />
    </>
  )
}
