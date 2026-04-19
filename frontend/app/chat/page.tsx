'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Bot } from 'lucide-react'
import { useAuth } from '@/hooks/use-auth'
import { ChatInterface } from '@/components/chat/ChatInterface'

export default function ChatPage() {
  const router = useRouter()
  const { user, isLoading } = useAuth()

  // Redirect to login if not authenticated
  useEffect(() => {
    if (!isLoading && !user) {
      router.replace('/login')
    }
  }, [isLoading, user, router])

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gray-50">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
      </div>
    )
  }

  if (!user) return null

  return (
    <div className="flex min-h-screen flex-col bg-gray-50">
      {/* Page header */}
      <header className="border-b border-gray-200 bg-white px-4 py-3 shadow-sm">
        <div className="mx-auto flex max-w-2xl items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600">
              <Bot className="h-4 w-4 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-gray-900">Task Assistant</h1>
              <p className="text-xs text-gray-500">Manage your tasks with natural language</p>
            </div>
          </div>
          <button
            onClick={() => router.push('/dashboard')}
            className="text-xs text-gray-500 hover:text-gray-700 transition-colors"
          >
            ← Back to Dashboard
          </button>
        </div>
      </header>

      {/* Chat area */}
      <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col px-4 py-4">
        <ChatInterface userId={user.id} />
      </main>
    </div>
  )
}
