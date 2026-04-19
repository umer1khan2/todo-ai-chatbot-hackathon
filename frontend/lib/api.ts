import { authClient } from './auth'
import type { Task, CreateTaskPayload, UpdateTaskPayload } from '@/types/task'

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

async function getAuthHeader(): Promise<Record<string, string>> {
  const session = await authClient.getSession()
  const token = (session?.data as any)?.session?.token
  if (!token) {
    if (typeof window !== 'undefined') {
      window.location.href = '/login'
    }
    throw new Error('Not authenticated')
  }
  return { Authorization: `Bearer ${token}` }
}

// ---------------------------------------------------------------------------
// Chat API types (Phase III)
// ---------------------------------------------------------------------------

export interface ChatResponse {
  conversation_id: string
  message_id: string
  role: 'assistant'
  content: string
  created_at: string
}

export interface MessageItem {
  message_id: string
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

export interface MessageHistoryResponse {
  conversation_id: string
  messages: MessageItem[]
}

// ---------------------------------------------------------------------------
// Chat API functions (Phase III)
// ---------------------------------------------------------------------------

export async function getUserConversation(
  userId: string,
): Promise<{ conversation_id: string }> {
  const headers = await getAuthHeader()
  const res = await fetch(`${BASE_URL}/api/${userId}/conversations`, {
    headers,
    cache: 'no-store',
  }).catch(() => { throw new Error('Network error.') })
  if (res.status === 404) throw new Error('No conversation')
  if (!res.ok) throw new Error(`Failed to load conversation: ${res.status}`)
  return res.json()
}

export async function sendChatMessage(
  userId: string,
  message: string,
): Promise<ChatResponse> {
  const headers = await getAuthHeader()
  const res = await fetch(`${BASE_URL}/api/${userId}/chat`, {
    method: 'POST',
    headers: { ...headers, 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  }).catch(() => { throw new Error('Network error. Check your connection.') })

  if (res.ok) return res.json()
  if (res.status === 401) {
    await authClient.signOut()
    window.location.href = '/login'
    throw new Error('Session expired')
  }
  let detail = 'Something went wrong. Please try again.'
  try {
    const body = await res.json()
    if (body?.detail) detail = body.detail
  } catch { /* ignore */ }
  throw new Error(detail)
}

export async function fetchMessageHistory(
  userId: string,
  conversationId: string,
): Promise<MessageHistoryResponse> {
  const headers = await getAuthHeader()
  const res = await fetch(
    `${BASE_URL}/api/${userId}/conversations/${conversationId}/messages`,
    { headers, cache: 'no-store' },
  ).catch(() => { throw new Error('Network error. Check your connection.') })

  if (res.ok) return res.json()
  if (res.status === 404) return { conversation_id: conversationId, messages: [] }
  throw new Error(`Failed to load chat history: ${res.status}`)
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (res.ok) {
    if (res.status === 204) return undefined as T
    return res.json() as Promise<T>
  }

  if (res.status === 401) {
    await authClient.signOut()
    if (typeof window !== 'undefined') {
      // Show a brief toast before redirect — caught by the global toast listener
      const event = new CustomEvent('session-expired')
      window.dispatchEvent(event)
      setTimeout(() => { window.location.href = '/login' }, 1500)
    }
    throw new Error('Session expired')
  }

  if (res.status === 404) throw new Error('Task not found')
  if (res.status === 422) throw new Error('Invalid data submitted')

  let message = 'Something went wrong. Please try again.'
  try {
    const body = await res.json()
    if (body?.detail) message = body.detail
  } catch {
    // ignore parse errors
  }
  throw new Error(message)
}

export async function getTasks(userId: string): Promise<Task[]> {
  const headers = await getAuthHeader()
  const res = await fetch(`${BASE_URL}/api/${userId}/tasks`, {
    headers,
    cache: 'no-store',
  }).catch(() => { throw new Error('Network error. Check your connection.') })
  return handleResponse<Task[]>(res)
}

export async function createTask(
  userId: string,
  data: CreateTaskPayload,
): Promise<Task> {
  const headers = await getAuthHeader()
  const res = await fetch(`${BASE_URL}/api/${userId}/tasks`, {
    method: 'POST',
    headers: { ...headers, 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).catch(() => { throw new Error('Network error. Check your connection.') })
  return handleResponse<Task>(res)
}

export async function updateTask(
  userId: string,
  id: string,
  data: UpdateTaskPayload,
): Promise<Task> {
  const headers = await getAuthHeader()
  const res = await fetch(`${BASE_URL}/api/${userId}/tasks/${id}`, {
    method: 'PUT',
    headers: { ...headers, 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).catch(() => { throw new Error('Network error. Check your connection.') })
  return handleResponse<Task>(res)
}

export async function deleteTask(userId: string, id: string): Promise<void> {
  const headers = await getAuthHeader()
  const res = await fetch(`${BASE_URL}/api/${userId}/tasks/${id}`, {
    method: 'DELETE',
    headers,
  }).catch(() => { throw new Error('Network error. Check your connection.') })
  return handleResponse<void>(res)
}

export async function toggleComplete(userId: string, id: string): Promise<Task> {
  const headers = await getAuthHeader()
  const res = await fetch(`${BASE_URL}/api/${userId}/tasks/${id}/complete`, {
    method: 'PATCH',
    headers,
  }).catch(() => { throw new Error('Network error. Check your connection.') })
  return handleResponse<Task>(res)
}
