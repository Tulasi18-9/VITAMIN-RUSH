import { Bot, CalendarDays, ChartNoAxesCombined, FileText, Repeat2, ScanLine, Search, Sparkles, UserRound } from 'lucide-react'

/** Product modules and the phase that delivers each. Set `path` once a module really works. */
export const modules = [
  { id: 'reports', name: 'Report analyzer', icon: FileText, phase: 4, path: '/reports', text: 'Upload a lab report and read each nutrition marker beside the range printed on it, in plain language.' },
  { id: 'swap', name: 'Nutrition Swap Engine', icon: Repeat2, phase: 3, path: '/swap', text: 'Out of budget or out of stock? Find a food with similar nutrients that you can actually get.' },
  { id: 'foods', name: 'Food explorer', icon: Search, phase: 3, path: '/foods', text: 'Search and compare everyday Indian and global foods, with the source shown for every value.' },
  { id: 'planner', name: 'Weekly meal planner', icon: CalendarDays, phase: 5, path: '/planner', text: 'Seven days of meals shaped by your diet, allergies and budget, with a grocery list to match.' },
  { id: 'assistant', name: 'Nutrition assistant', icon: Bot, phase: 5, path: '/assistant', text: 'Ask what to cook, what to swap or what a nutrient does, and get an answer that respects your diet.' },
  { id: 'scanner', name: 'Food scanner', icon: ScanLine, phase: 5, path: '/scanner', text: 'Photograph a dish, confirm what it is, set the portion and see an estimate.' },
  { id: 'tracking', name: 'Daily tracking', icon: ChartNoAxesCombined, phase: 6, text: 'Log meals and water, then see your real week in clear charts.' },
  { id: 'foryou', name: 'For you', icon: Sparkles, phase: 3, path: '/for-you', text: 'Food ideas matched to your diet, allergies, goals and budget, each with the reason why.' },
  { id: 'profile', name: 'Account and profile', icon: UserRound, phase: 2, path: '/profile', text: 'Your account, diet, allergies, goals and food budget in one private place.' },
]
