import { z } from 'zod'
import { activityLevels, diets, genders, goals, restrictions } from './profileOptions'

// Zod's faster mode builds code from text, which our security policy blocks online.
z.config({ jitless: true })

const ids = (options) => options.map(([id]) => id)
const name = z.string().trim().min(1, 'Enter your name').max(120, 'Use 120 characters or fewer')
const email = z.string().trim().pipe(z.email('Enter a valid email address'))
const wholeNumber = (min, max, message) => z.number(message).int(message).min(min, message).max(max, message).nullable()
const weightMessage = 'Enter a weight from 25 to 300 kg'

const newPassword = z.string().min(10, 'Use at least 10 characters').max(128, 'Use 128 characters or fewer')

export const loginSchema = z.object({ email, password: z.string().min(1, 'Enter your password') })
export const registerSchema = z.object({
  full_name: name,
  email,
  password: newPassword,
})
export const passwordSchema = z.object({ current_password: z.string().min(1, 'Enter your current password'), new_password: newPassword })
export const profileSchema = z.object({
  full_name: name,
  age: wholeNumber(13, 120, 'Enter an age from 13 to 120'),
  gender: z.enum(ids(genders)).nullable(),
  weight_kg: z.number(weightMessage).min(25, weightMessage).max(300, weightMessage).nullable(),
  height_cm: wholeNumber(100, 250, 'Enter a height from 100 to 250 cm, without decimals'),
  diet: z.enum(ids(diets)).nullable(),
  activity_level: z.enum(ids(activityLevels)).nullable(),
  weekly_budget_inr: wholeNumber(100, 100000, 'Enter an amount from ₹100 to ₹1,00,000'),
  allergies: z.array(z.string()).max(25, 'Choose up to 25 allergies'),
  restrictions: z.array(z.enum(ids(restrictions))),
  goals: z.array(z.enum(ids(goals))),
})

/** For register(): an empty number box means "no answer", not zero. */
export const optionalNumber = { setValueAs: (v) => (v === '' || v == null ? null : Number(v)) }

/** Puts server validation messages beside their fields and returns the general message. */
export function applyServerErrors(error, setError, fields) {
  let matched = false
  for (const { field, message } of error.details ?? []) {
    const key = field.split('.')[1]
    if (fields.includes(key)) {
      setError(key, { message: message.replace(/^Value error, /, '') })
      matched = true
    }
  }
  return matched ? 'Please check the highlighted answers.' : error.message
}
