import { Link } from 'react-router-dom'

const styles = {
  primary: 'bg-turmeric text-forest shadow-glow hover:bg-saffron',
  outline: 'border border-current hover:bg-cream/10',
  dark: 'bg-forest text-cream hover:bg-curry',
}

/** Renders a router link when `to` is given, otherwise a real button. */
export default function Button({ variant = 'primary', to, className = '', ...props }) {
  const classes = `inline-flex min-h-12 items-center justify-center gap-2 rounded-full px-6 font-semibold transition duration-200 hover:-translate-y-0.5 active:translate-y-0 ${styles[variant]} ${className}`
  return to ? <Link to={to} className={classes} {...props} /> : <button type="button" className={classes} {...props} />
}
