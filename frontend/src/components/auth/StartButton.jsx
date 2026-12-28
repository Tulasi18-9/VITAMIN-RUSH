import { useAuth } from '../../context/AuthContext'
import Button from '../common/Button'

/** The main call to action: sign up, or go to the dashboard when already logged in. */
export default function StartButton({ children, ...props }) {
  const member = useAuth().status === 'member'
  return <Button to={member ? '/dashboard' : '/register'} {...props}>{member ? 'Open dashboard' : 'Get Started'}{children}</Button>
}
