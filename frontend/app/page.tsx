'use client'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

export default function Home() {
  const router = useRouter()

  useEffect(() => {
    // Redirect to chat if already logged in, else to login
    const token = localStorage.getItem('medibot_token')
    router.replace(token ? '/chat' : '/login')
  }, [router])

  return null
}
