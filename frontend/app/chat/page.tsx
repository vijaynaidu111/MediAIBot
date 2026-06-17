'use client'
import { useEffect, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { sendMessage, getCollections, ChatResponse } from '@/lib/api'
import ReactMarkdown from 'react-markdown'

interface Message {
  role: 'user' | 'bot'
  text: string
  data?: ChatResponse
}

const ROLE_COLORS: Record<string, string> = {
  doctor:            'bg-sky-400/20 text-sky-200 border border-sky-400/30',
  nurse:             'bg-emerald-400/20 text-emerald-200 border border-emerald-400/30',
  billing_executive: 'bg-amber-400/20 text-amber-200 border border-amber-400/30',
  technician:        'bg-violet-400/20 text-violet-200 border border-violet-400/30',
  admin:             'bg-rose-400/20 text-rose-200 border border-rose-400/30',
}

const ROLE_DOT: Record<string, string> = {
  doctor:            'bg-sky-400',
  nurse:             'bg-emerald-400',
  billing_executive: 'bg-amber-400',
  technician:        'bg-violet-400',
  admin:             'bg-rose-400',
}

export default function ChatPage() {
  const router    = useRouter()
  const bottomRef = useRef<HTMLDivElement>(null)

  const [token, setToken]             = useState('')
  const [role, setRole]               = useState('')
  const [username, setUsername]       = useState('')
  const [displayName, setDisplayName] = useState('')
  const [collections, setCollections] = useState<string[]>([])
  const [messages, setMessages]         = useState<Message[]>([])
  const [input, setInput]               = useState('')
  const [loading, setLoading]           = useState(false)
  const [openSources, setOpenSources]   = useState<Set<number>>(new Set())

  useEffect(() => {
    const t = localStorage.getItem('medibot_token')
    const r = localStorage.getItem('medibot_role')
    const u = localStorage.getItem('medibot_username')
    const d = localStorage.getItem('medibot_display_name')
    if (!t || !r) { router.replace('/login'); return }
    setToken(t); setRole(r); setUsername(u || ''); setDisplayName(d || u || '')
    getCollections(r, t).then(setCollections)
  }, [router])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function logout() {
    localStorage.clear()
    router.replace('/login')
  }

  async function handleSend() {
    if (!input.trim() || loading) return
    const question = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: question }])
    setLoading(true)

    try {
      const data = await sendMessage(question, token)
      setMessages(prev => [...prev, { role: 'bot', text: data.answer, data }])
    } catch {
      setMessages(prev => [...prev, { role: 'bot', text: 'Something went wrong. Please try again.' }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex h-screen bg-slate-50">

      {/* Sidebar */}
      <aside className="w-60 bg-gradient-to-b from-slate-900 via-slate-800 to-slate-900 flex flex-col items-center py-7 px-4 gap-0 shadow-xl border-r border-slate-700/30">

        {/* Logo — centered */}
        <div className="flex flex-col items-center gap-2 w-full">
          <div className="w-12 h-12 bg-teal-600/20 border border-teal-500/30 rounded-2xl flex items-center justify-center shadow-md">
            <span className="text-teal-400 font-extrabold text-xl tracking-tighter">M</span>
          </div>
          <div className="text-center">
            <h1 className="text-slate-100 font-extrabold text-lg tracking-tight">
              Medi<span className="text-teal-400">Bot</span>
            </h1>
            <p className="text-slate-500 text-[9px] tracking-widest uppercase mt-0.5">MediAssist Health Network</p>
          </div>
        </div>

        <div className="w-full h-px bg-gradient-to-r from-transparent via-slate-600/60 to-transparent my-6" />

        {/* User profile — centered */}
        <div className="flex flex-col items-center gap-2 w-full">
          <div className="w-14 h-14 rounded-full bg-gradient-to-br from-teal-600 to-teal-700 flex items-center justify-center text-white font-extrabold text-xl shadow-md ring-4 ring-slate-700/60">
            {displayName.charAt(0).toUpperCase()}
          </div>
          <div className="text-center">
            <p className="text-[9px] text-slate-500 uppercase tracking-widest font-semibold mb-0.5">Logged in as</p>
            <p className="text-slate-200 font-semibold text-sm tracking-tight">{displayName}</p>
          </div>
          <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[10px] font-bold ${ROLE_COLORS[role] || 'bg-slate-700/50 text-slate-300'}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${ROLE_DOT[role] || 'bg-teal-400'}`} />
            {role.replace('_', ' ')}
          </span>
        </div>

        <div className="w-full h-px bg-gradient-to-r from-transparent via-slate-600/60 to-transparent my-6" />

        {/* Collections */}
        <div className="flex flex-col gap-2 w-full">
          <p className="text-slate-500 text-[9px] uppercase tracking-widest font-semibold text-center mb-1">
            You have access to
          </p>
          <ul className="flex flex-col gap-1.5">
            {collections.map((c, i) => (
              <li key={c} className="flex items-center gap-3 bg-slate-700/30 hover:bg-slate-700/50 border border-slate-600/30 hover:border-teal-500/30 px-3 py-2.5 rounded-xl transition-all cursor-default">
                <span className="w-5 h-5 rounded-md bg-teal-500/15 border border-teal-500/20 flex items-center justify-center text-teal-400 font-bold text-[10px] flex-shrink-0">
                  {i + 1}
                </span>
                <span className="text-slate-300 text-xs font-medium capitalize">{c}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Sign out */}
        <button
          onClick={logout}
          className="mt-auto w-full flex items-center justify-center gap-2 py-2.5 rounded-xl text-xs font-semibold text-slate-400 hover:text-rose-400 bg-slate-700/20 hover:bg-rose-500/10 border border-slate-600/30 hover:border-rose-500/20 transition-all"
        >
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h6a2 2 0 012 2v1" />
          </svg>
          Sign out
        </button>

      </aside>

      {/* Main chat area */}
      <div className="flex flex-col flex-1">

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6 flex flex-col gap-4 bg-slate-50">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center mt-24 gap-3">
              <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-teal-500 to-emerald-600 flex items-center justify-center shadow-lg">
                <span className="text-white font-black text-2xl">M</span>
              </div>
              <p className="text-slate-400 text-sm text-center">
                Ask MediBot anything about your accessible documents.
              </p>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-2xl rounded-2xl px-4 py-3 text-sm ${
                msg.role === 'user'
                  ? 'bg-gradient-to-br from-teal-600 to-emerald-600 text-white shadow-md'
                  : 'bg-white border border-slate-200 shadow-sm text-slate-800'
              }`}>

                {msg.role === 'user' ? (
                  <p className="whitespace-pre-wrap">{msg.text}</p>
                ) : (
                  <div className="prose prose-sm prose-slate max-w-none
                    prose-p:my-1 prose-p:leading-relaxed
                    prose-strong:text-slate-800 prose-strong:font-semibold
                    prose-ul:my-1 prose-ul:pl-4 prose-li:my-0.5
                    prose-ol:my-1 prose-ol:pl-4
                    prose-headings:text-slate-800 prose-headings:font-semibold prose-headings:mt-2 prose-headings:mb-1
                    prose-em:text-slate-500">
                    <ReactMarkdown>{msg.text}</ReactMarkdown>
                  </div>
                )}

                {msg.role === 'bot' && msg.data && (
                  <div className="mt-3 flex flex-col gap-2">

                    {msg.data.sources.length > 0 && (
                      <div className="border-t pt-2 mt-1">
                        <button
                          onClick={() => setOpenSources(prev => {
                            const next = new Set(prev)
                            next.has(i) ? next.delete(i) : next.add(i)
                            return next
                          })}
                          className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-600 font-semibold transition-colors"
                        >
                          <svg
                            className={`w-3 h-3 transition-transform ${openSources.has(i) ? 'rotate-90' : ''}`}
                            fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}
                          >
                            <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                          </svg>
                          {openSources.has(i) ? 'Hide' : 'Show'} sources ({msg.data.sources.length})
                        </button>

                        {openSources.has(i) && (
                          <div className="mt-1.5 flex flex-col gap-1">
                            {msg.data.sources.map((s, j) => (
                              <div key={j} className="text-xs bg-slate-50 rounded-lg px-2.5 py-1.5 border border-slate-100 flex items-start gap-1.5">
                                <span className="text-teal-500 mt-0.5">▸</span>
                                <span>
                                  <span className="font-semibold text-slate-700">{s.source_document}</span>
                                  <span className="text-slate-400"> · {s.section_title}</span>
                                  <span className="ml-1 text-teal-600 font-medium">[{s.collection}]</span>
                                </span>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}

                    {msg.data.sources.length === 0 && msg.data.retrieval_type === 'hybrid_rag' && (
                      <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-1">
                        As a <strong>{role.replace('_', ' ')}</strong>, you can only access:{' '}
                        {collections.join(', ')}. This query may be outside your permitted collections.
                      </p>
                    )}

                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex justify-start">
              <div className="bg-white border border-slate-200 shadow-sm rounded-2xl px-4 py-3 text-sm text-slate-400 flex items-center gap-2">
                <span className="inline-flex gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-teal-400 animate-bounce [animation-delay:0ms]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-teal-400 animate-bounce [animation-delay:150ms]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-teal-400 animate-bounce [animation-delay:300ms]" />
                </span>
                MediBot is thinking...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input bar */}
        <div className="border-t border-slate-200 bg-white p-4 flex gap-3">
          <input
            className="flex-1 border border-slate-200 rounded-xl px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-400 focus:border-transparent bg-slate-50"
            placeholder="Ask MediBot a question..."
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleSend()}
          />
          <button
            onClick={handleSend}
            disabled={loading}
            className="bg-gradient-to-r from-teal-600 to-emerald-600 text-white rounded-xl px-5 py-2 text-sm font-semibold hover:from-teal-700 hover:to-emerald-700 disabled:opacity-50 transition shadow-sm"
          >
            Send
          </button>
        </div>

      </div>
    </div>
  )
}
