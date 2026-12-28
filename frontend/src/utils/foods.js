import { Apple, Bean, Beef, Carrot, Cookie, CookingPot, Droplet, Egg, Fish, GlassWater, Leaf, Milk, Nut, Package, Wheat } from 'lucide-react'

/** Name, icon and tile colour for each food category in the API. */
export const categories = {
  grains: ['Grains and breads', Wheat, 'bg-turmeric text-forest'],
  dishes: ['Cooked dishes', CookingPot, 'bg-saffron text-forest'],
  legumes: ['Dals and beans', Bean, 'bg-curry text-cream'],
  dairy: ['Dairy', Milk, 'bg-cream text-forest'],
  eggs: ['Eggs', Egg, 'bg-saffron text-forest'],
  meat: ['Chicken', Beef, 'bg-turmeric text-forest'],
  fish: ['Fish and seafood', Fish, 'bg-cream text-forest'],
  greens: ['Leafy greens', Leaf, 'bg-leaf text-forest'],
  vegetables: ['Vegetables', Carrot, 'bg-leaf text-forest'],
  fruit: ['Fruit', Apple, 'bg-turmeric text-forest'],
  nuts: ['Nuts and seeds', Nut, 'bg-saffron text-forest'],
  fats: ['Oils and ghee', Droplet, 'bg-turmeric text-forest'],
  drinks: ['Drinks', GlassWater, 'bg-cream text-forest'],
  sweets: ['Sweets', Cookie, 'bg-saffron text-forest'],
  packaged: ['Packaged', Package, 'bg-cream text-forest'],
}
export const dietNames = { vegan: 'Vegan', vegetarian: 'Vegetarian', eggetarian: 'Contains egg', non_vegetarian: 'Non-vegetarian' }
export const costNames = { 1: 'Low cost', 2: 'Medium cost', 3: 'Higher cost' }

/** Amount in a portion, or null when the source has no value. */
export const inPortion = (food, nutrient, grams = food.serving_grams) => {
  const amount = food.per_100g[nutrient]
  return amount === null || amount === undefined ? null : (amount * grams) / 100
}

export const formatRange = ({ energy_low: low, energy_high: high }) => `${low.toLocaleString('en-IN')} to ${high.toLocaleString('en-IN')} kcal`

export function formatAmount(value, unit) {
  if (value === null) return 'Not available'
  const text = value === 0 ? '0' : value < 0.1 ? 'under 0.1' : value < 10 ? String(Number(value.toFixed(1))) : Math.round(value).toLocaleString('en-IN')
  return `${text} ${unit}`
}
