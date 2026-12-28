import { Bot, CalendarDays, ChartNoAxesCombined, FileText, Repeat2, ScanLine, Search, Sparkles, UserRound } from 'lucide-react'

/** Product modules, in menu order. Add one only once it really works. */
export const modules = [
  { id: 'reports', name: 'Report analyzer', icon: FileText, path: '/reports', text: 'Upload a lab report and read each nutrition marker beside the range printed on it, in plain language.' },
  { id: 'swap', name: 'Nutrition Swap Engine', icon: Repeat2, path: '/swap', text: 'Out of budget or out of stock? Find a food with similar nutrients that you can actually get.' },
  { id: 'foods', name: 'Food explorer', icon: Search, path: '/foods', text: 'Search and compare everyday Indian and global foods, with the source shown for every value.' },
  { id: 'planner', name: 'Weekly meal planner', icon: CalendarDays, path: '/planner', text: 'Seven days of meals shaped by your diet, allergies and budget, with a grocery list to match.' },
  { id: 'assistant', name: 'Nutrition assistant', icon: Bot, path: '/assistant', text: 'Ask what to cook, what to swap or what a nutrient does, and get an answer that respects your diet.' },
  { id: 'scanner', name: 'Food scanner', icon: ScanLine, path: '/scanner', text: 'Photograph a dish, confirm what it is, set the portion and see an estimate.' },
  { id: 'tracking', name: 'Daily tracking', icon: ChartNoAxesCombined, path: '/tracking', text: 'Log meals, water and habits, then see your real week in clear charts.' },
  { id: 'foryou', name: 'For you', icon: Sparkles, path: '/for-you', text: 'Food ideas matched to your diet, allergies, goals and budget, each with the reason why.' },
  { id: 'profile', name: 'Account and profile', icon: UserRound, path: '/profile', text: 'Your account, diet, allergies, goals and food budget in one private place.' },
]
