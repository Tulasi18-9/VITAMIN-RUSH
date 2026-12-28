import { useState } from 'react'
import { categories } from '../../utils/foods'

/** A coloured tile for the category, covered by the product photo once one has loaded. */
export default function FoodImage({ food, className = '' }) {
  const [loaded, setLoaded] = useState(false)
  const [, Icon, colour] = categories[food.category]
  return (
    <div className={`relative grid shrink-0 place-items-center overflow-hidden rounded-2xl ${colour} ${className}`}>
      <Icon aria-hidden="true" className="size-1/2" strokeWidth={1.6} />
      {food.image_url && <img src={food.image_url} alt="" referrerPolicy="no-referrer" onLoad={() => setLoaded(true)} className={`absolute inset-0 size-full bg-white object-contain ${loaded ? '' : 'opacity-0'}`} />}
    </div>
  )
}
