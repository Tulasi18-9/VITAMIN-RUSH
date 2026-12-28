import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { saveProfile } from '../../services/profile'
import * as options from '../../utils/profileOptions'
import { applyServerErrors, optionalNumber, profileSchema } from '../../utils/schemas'
import Button from '../common/Button'
import ChoiceGroup from '../common/ChoiceGroup'
import Field from '../common/Field'
import AllergyPicker from './AllergyPicker'

const fields = Object.keys(profileSchema.shape)
const toValues = (profile) => Object.fromEntries(fields.map((f) => [f, profile[f]]))

function Section({ title, className, children }) {
  return <section className={`space-y-7 rounded-card p-6 text-forest sm:p-8 ${className}`}><h2 className="text-2xl">{title}</h2>{children}</section>
}

export default function ProfileForm({ profile, onSaved }) {
  const [justSaved, setJustSaved] = useState(false)
  const { register, control, handleSubmit, reset, setError, formState: { errors, isSubmitting, isDirty } } = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: toValues(profile),
  })
  const submit = handleSubmit(async (values) => {
    try {
      const saved = await saveProfile(values)
      reset(toValues(saved))
      setJustSaved(true)
      onSaved(saved)
    } catch (error) {
      setError('root', { message: applyServerErrors(error, setError, fields) })
    }
  })
  const choice = (name, props, Component = ChoiceGroup) => (
    <Controller name={name} control={control} render={({ field }) => <Component name={name} value={field.value} onChange={field.onChange} error={errors[name]?.message} {...props} />} />
  )

  return (
    <form noValidate onSubmit={submit} className="mt-8 space-y-4">
      <Section title="About you" className="bg-cream">
        <Field label="Your name" autoComplete="name" error={errors.full_name?.message} {...register('full_name')} />
        <div className="grid gap-5 sm:grid-cols-3">
          <Field label="Age" type="number" inputMode="numeric" error={errors.age?.message} {...register('age', optionalNumber)} />
          <Field label="Weight (kg)" type="number" inputMode="decimal" step="any" error={errors.weight_kg?.message} {...register('weight_kg', optionalNumber)} />
          <Field label="Height (cm)" type="number" inputMode="numeric" hint="5 feet is 152 cm" error={errors.height_cm?.message} {...register('height_cm', optionalNumber)} />
        </div>
        {choice('gender', { legend: 'Gender', hint: 'Calorie and iron needs differ between women and men.', options: options.genders })}
        {choice('activity_level', { legend: 'A usual day', options: options.activityLevels })}
      </Section>
      <Section title="How you eat" className="bg-leaf">
        {choice('diet', { legend: 'Diet', options: options.diets })}
        {choice('restrictions', { legend: 'Food restrictions', multiple: true, options: options.restrictions })}
        {choice('allergies', {}, AllergyPicker)}
      </Section>
      <Section title="What you want" className="bg-saffron">
        {choice('goals', { legend: 'Nutrition goals', hint: 'Choose as many as you like.', multiple: true, options: options.goals })}
        <div className="max-w-xs"><Field label="Weekly food budget (₹)" type="number" inputMode="numeric" hint="For one person. Leave empty if you prefer." error={errors.weekly_budget_inr?.message} {...register('weekly_budget_inr', optionalNumber)} /></div>
      </Section>
      <div className="sticky bottom-3 z-10 grid grid-cols-[1fr_auto] items-center gap-3 rounded-[2rem] border border-cream/20 bg-forest p-3 pl-6">
        <p role="status" className="font-medium">{isDirty ? 'You have unsaved changes' : justSaved ? 'Profile saved' : 'Everything is up to date'}</p>
        <Button type="submit" disabled={isSubmitting} className="disabled:opacity-60">{isSubmitting ? 'Saving' : 'Save profile'}</Button>
        {errors.root && <p role="alert" className="col-span-2 font-medium text-saffron">{errors.root.message}</p>}
      </div>
    </form>
  )
}
