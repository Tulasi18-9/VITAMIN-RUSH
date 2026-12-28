import { motion } from 'framer-motion'

/** A small rise on scroll. Content stays readable even if the animation never runs. */
export default function Reveal({ delay = 0, ...props }) {
  return <motion.div initial={{ y: 28 }} whileInView={{ y: 0 }} viewport={{ once: true, margin: '-60px' }} transition={{ duration: 0.6, delay, ease: [0.2, 0.8, 0.2, 1] }} {...props} />
}
