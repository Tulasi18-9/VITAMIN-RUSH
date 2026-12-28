import { SendHorizontal, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import Button from '../components/common/Button'
import { deleteChat, getChat, listChats, sendMessage } from '../services/assistant'

const ideas = ['Which foods are rich in iron?', 'What can I eat instead of paneer?', 'How much protein is in rajma?', 'Give me a dinner idea', 'Compare milk and curd']

function Message({ message }) {
  const mine = message.role === 'user'
  return (
    <li className={`max-w-[85%] rounded-card p-5 ${mine ? 'self-end bg-turmeric text-forest' : 'glass self-start'}`}>
      <p className="sr-only">{mine ? 'You' : 'Assistant'}</p>
      <p className="whitespace-pre-line wrap-anywhere">{message.text}</p>
      {message.links.length > 0 && <ul className="mt-4 flex flex-wrap gap-2">{message.links.map((l) => <li key={l.path}><Link to={l.path} className="flex min-h-11 items-center rounded-full bg-leaf px-4 text-sm font-semibold text-forest hover:bg-saffron">{l.label}</Link></li>)}</ul>}
      {message.source === 'ollama' && <p className="mt-3 text-sm text-cream/75">Worded by a local AI model, from our food data</p>}
    </li>
  )
}

export default function AssistantPage() {
  const [chats, setChats] = useState([])
  const [chatId, setChatId] = useState(null)
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [waiting, setWaiting] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const end = useRef(null)
  const input = useRef(null)

  useEffect(() => {
    const controller = new AbortController()
    listChats(controller.signal).then(setChats).catch((e) => e.name !== 'AbortError' && setError(e.message))
    return () => controller.abort()
  }, [])
  useEffect(() => { if (messages.length || waiting) end.current?.scrollIntoView?.({ block: 'end' }) }, [messages, waiting])

  /** Runs one request at a time and shows its error. */
  async function run(action) {
    if (busy) return
    setBusy(true)
    setError('')
    try { await action() } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const startNew = () => { setChatId(null); setMessages([]); setError(''); input.current?.focus() }
  const openChat = (id) => (id ? run(async () => { const chat = await getChat(id); setChatId(id); setMessages(chat.messages) }) : startNew())
  const remove = () => run(async () => { await deleteChat(chatId); setChats(chats.filter((c) => c.id !== chatId)); startNew() })
  const ask = (question) => run(async () => {
    setText('')
    setWaiting(question)
    try {
      const reply = await sendMessage(question, chatId)
      setMessages((m) => [...m, reply.question, reply.answer])
      if (!chatId) { setChatId(reply.session_id); setChats((c) => [{ id: reply.session_id, title: question }, ...c]) }
    } catch (e) {
      setText(question)
      throw e
    } finally {
      setWaiting('')
    }
  })

  return (
    <div className="mx-auto flex min-h-[calc(100dvh-4rem)] max-w-4xl flex-col">
      <title>Nutrition assistant | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Nutrition assistant</h1>
      <p className="mt-3 max-w-2xl text-lg text-cream/80">Ask about foods, nutrients, swaps and meals. Answers come from our food data and your profile, and are not medical advice.</p>
      {chats.length > 0 && (
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <select aria-label="Saved chats" value={chatId ?? ''} disabled={busy} onChange={(e) => openChat(e.target.value)} className="min-h-12 max-w-full min-w-0 flex-1 basis-60 rounded-full bg-cream px-5 text-base text-forest sm:max-w-sm"><option value="">New chat</option>{chats.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}</select>
          {chatId && <><Button variant="outline" disabled={busy} onClick={startNew}>New chat</Button><button type="button" aria-label="Delete this chat" disabled={busy} onClick={remove} className="grid size-12 place-items-center rounded-full border border-cream/40 hover:bg-cream/10"><Trash2 aria-hidden="true" className="size-5" /></button></>}
        </div>
      )}
      {!messages.length && !waiting && <ul className="mt-8 flex flex-wrap gap-3">{ideas.map((q) => <li key={q}><button type="button" disabled={busy} onClick={() => ask(q)} className="min-h-12 rounded-full bg-leaf px-5 font-semibold text-forest hover:bg-saffron">{q}</button></li>)}</ul>}
      <div role="log" aria-label="Chat"><ul className="mt-8 flex flex-col gap-4">
        {messages.map((m) => <Message key={m.id} message={m} />)}
        {waiting && <><Message message={{ role: 'user', text: waiting, links: [] }} /><li className="glass self-start rounded-card p-5">Looking that up</li></>}
      </ul></div>
      <div ref={end} className="h-6 scroll-mb-24" />
      <form onSubmit={(e) => { e.preventDefault(); if (text.trim()) ask(text.trim()) }} className="sticky bottom-0 mt-auto bg-forest pt-2 pb-3">
        {error && <p role="alert" className="mb-3 rounded-3xl border border-saffron/60 p-4 text-saffron">{error}</p>}
        <div className="flex gap-2 rounded-full bg-cream p-1.5 text-forest">
          <input ref={input} aria-label="Your question" value={text} maxLength={500} autoComplete="off" placeholder="Ask a food question" onChange={(e) => setText(e.target.value)} className="min-h-12 min-w-0 flex-1 rounded-full px-5 text-base placeholder:text-forest/70" />
          <button type="submit" aria-label="Send" disabled={busy} className="grid size-12 shrink-0 place-items-center rounded-full bg-turmeric hover:bg-saffron disabled:opacity-60"><SendHorizontal aria-hidden="true" className="size-5" /></button>
        </div>
      </form>
    </div>
  )
}
