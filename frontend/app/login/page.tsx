'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { loginUser } from '@/lib/api'

export default function LoginPage() {
  const router = useRouter()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError]       = useState('')
  const [loading, setLoading]   = useState(false)

  async function handleLogin(u: string, p: string) {
    setLoading(true)
    setError('')
    try {
      const data = await loginUser(u, p)
      localStorage.setItem('medibot_token',        data.access_token)
      localStorage.setItem('medibot_role',         data.role)
      localStorage.setItem('medibot_username',     data.username)
      localStorage.setItem('medibot_display_name', data.display_name)
      router.push('/chat')
    } catch {
      setError('Invalid username or password.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 via-teal-50/40 to-stone-100">

      {/* Subtle background blobs */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        <div className="absolute top-1/4 -left-20 w-72 h-72 rounded-full bg-teal-200/30 blur-3xl" />
        <div className="absolute bottom-1/4 -right-20 w-72 h-72 rounded-full bg-stone-200/40 blur-3xl" />
      </div>

      <div className="relative bg-white rounded-3xl shadow-xl border border-slate-100 p-8 w-full max-w-sm">

        {/* Header */}
        <div className="text-center mb-7">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-teal-600/10 border border-teal-600/15 shadow-sm mb-4">
            <svg className="w-7 h-7 text-teal-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-3-3v6m-7 4h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
          </div>
          <h1 className="text-2xl font-extrabold text-slate-800 tracking-tight">
            Medi<span className="text-teal-600">Bot</span>
          </h1>
          <p className="text-teal-600/70 text-[10px] font-semibold uppercase tracking-widest mt-1">
            MediAssist Health Network
          </p>
          <p className="text-slate-400 text-xs mt-1">Your intelligent clinical assistant</p>
        </div>

        {/* Form */}
        <div className="flex flex-col gap-3">
          <input
            className="bg-slate-50 border border-slate-200 text-slate-800 placeholder-slate-400 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500/40 focus:border-teal-500/50 transition"
            placeholder="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
          />
          <input
            className="bg-slate-50 border border-slate-200 text-slate-800 placeholder-slate-400 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500/40 focus:border-teal-500/50 transition"
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleLogin(username, password)}
          />
          {error && (
            <p className="text-rose-500 text-xs bg-rose-50 border border-rose-100 rounded-lg px-3 py-2">
              {error}
            </p>
          )}
          <button
            onClick={() => handleLogin(username, password)}
            disabled={loading}
            className="bg-teal-600 hover:bg-teal-700 text-white font-semibold rounded-xl px-4 py-2.5 text-sm disabled:opacity-50 transition shadow-sm mt-1"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </div>

      </div>
    </div>
  )
}
