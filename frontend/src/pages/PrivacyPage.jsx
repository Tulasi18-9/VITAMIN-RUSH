const sections = [
  ['What we save', ['Your name, email and a scrambled form of your password that cannot be read back.', 'Your answers about age, gender, weight, height, diet, allergies, restrictions, goals and food budget.', 'Results from lab reports that you upload, the line each result came from and the report date.', 'Your meal plans, grocery lists, assistant chats, and the meals, water and habits you log.']],
  ['What we never save', ['The report file itself, its name or its full text.', 'Photos you use in the food scanner.']],
  ['Who can see it', ['Only you, when you are logged in. The people who run this website could technically reach the database to keep it working.', 'We do not sell your data, show adverts or use tracking cookies. One cookie keeps you logged in.', 'Reports and photos are read on our own server and are not sent to any AI company.', 'If you look up a barcode, only its number is sent to Open Food Facts. Product photos load from their website.']],
  ['Where it is kept', ['In a database run by Neon, and on a server run by Render. Connections are encrypted.']],
  ['Your choices', ['You can change your answers at any time, and delete single reports, chats and logs.', 'You can delete your whole account on your profile page. Everything above goes with it at once. Backups kept by the database provider may last a little longer.']],
]

export default function PrivacyPage() {
  return (
    <article className="container-page max-w-4xl py-16">
      <title>Privacy | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">How we handle your data</h1>
      <p className="mt-4 max-w-2xl text-lg text-cream/85">Food and health answers are personal. This page says in plain words what happens to yours.</p>
      {sections.map(([title, points]) => <section key={title} className="mt-10"><h2 className="text-2xl">{title}</h2><ul className="mt-3 list-disc space-y-2 pl-5 marker:text-turmeric">{points.map((p) => <li key={p}>{p}</li>)}</ul></section>)}
      <p className="mt-10 rounded-card bg-curry p-6">Vitamin Rush is a personal learning project and not a medical service. Please do not rely on it for decisions about your health.</p>
    </article>
  )
}
