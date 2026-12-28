import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import AccountSection from '../components/profile/AccountSection'
import GuideCard from '../components/profile/GuideCard'
import ProfileForm from '../components/profile/ProfileForm'
import { useAuth } from '../context/AuthContext'
import { getProfile } from '../services/profile'

export default function ProfilePage() {
  const { user, setUser } = useAuth()
  const [{ profile, error }, setState] = useState({ profile: null, error: null })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    getProfile(controller.signal)
      .then((data) => setState({ profile: data, error: null }))
      .catch((e) => e.name !== 'AbortError' && setState({ profile: null, error: e.message }))
    return () => controller.abort()
  }, [attempt])

  if (error) return <LoadError message={error} onRetry={() => { setState({ profile: null, error: null }); setAttempt(attempt + 1) }} />
  if (!profile) return <Loader label="Loading your profile" />
  return (
    <div className="mx-auto max-w-4xl">
      <title>Your profile | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">{user.profile_complete ? 'Your profile' : 'Tell us how you eat'}</h1>
      <p className="mt-3 max-w-2xl text-lg text-cream/80">Your answers are private to your account and will shape your food suggestions. Every question except your name is optional.</p>
      {!user.profile_complete && <Link to="/dashboard" className="mt-2 inline-flex min-h-11 items-center font-semibold underline underline-offset-4">Do this later</Link>}
      <ProfileForm profile={profile} onSaved={(saved) => { setState({ profile: saved, error: null }); setUser({ ...user, full_name: saved.full_name, profile_complete: saved.is_complete }) }} />
      <GuideCard guide={profile.guide} note={profile.guide_note} />
      <AccountSection email={profile.email} />
    </div>
  )
}
