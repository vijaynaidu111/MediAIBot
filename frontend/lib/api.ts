const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface Source {
  source_document: string
  section_title: string
  collection: string
}

export interface ChatResponse {
  answer: string
  sources: Source[]
  retrieval_type: 'hybrid_rag' | 'sql_rag'
  role: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  role: string
  username: string
}

// POST /login
export async function loginUser(username: string, password: string): Promise<LoginResponse> {
  const res = await fetch(`${API_URL}/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!res.ok) throw new Error('Invalid username or password')
  return res.json()
}

// POST /chat
export async function sendMessage(question: string, token: string): Promise<ChatResponse> {
  const res = await fetch(`${API_URL}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ question }),
  })
  if (!res.ok) throw new Error('Failed to get response from MediBot')
  return res.json()
}

// GET /collections/{role}
export async function getCollections(role: string, token: string): Promise<string[]> {
  const res = await fetch(`${API_URL}/collections/${role}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!res.ok) return []
  const data = await res.json()
  return data.collections
}
