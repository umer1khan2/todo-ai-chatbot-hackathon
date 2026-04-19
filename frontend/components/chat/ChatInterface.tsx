'use client'

import { useState, useEffect, useRef, useCallback } from 'react'
import { Send, Loader2 } from 'lucide-react'
import {
  sendChatMessage,
  fetchMessageHistory,
  getUserConversation,
  type MessageItem,
} from '@/lib/api'
import { MessageList } from './MessageList'

interface ChatInterfaceProps {
  userId: string
}

export function ChatInterface({ userId }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<MessageItem[]>([])
  const [conversationId, setConversationId] = useState<string | undefined>()
  const [input, setInput] = useState('')
  const [isPending, setIsPending] = useState(false)
  const [isLoadingHistory, setIsLoadingHistory] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  // On mount: fetch conversation ID, then load history
  useEffect(() => {
    let cancelled = false
    async function loadHistory() {
      setIsLoadingHistory(true)
      try {
        const conv = await getUserConversation(userId)
        if (cancelled) return
        setConversationId(conv.conversation_id)
        const history = await fetchMessageHistory(userId, conv.conversation_id)
        if (!cancelled) setMessages(history.messages)
      } catch {
        // No conversation yet — start fresh, no error shown
      } finally {
        if (!cancelled) setIsLoadingHistory(false)
      }
    }
    loadHistory()
    return () => { cancelled = true }
  }, [userId])

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = useCallback(async () => {
    const text = input.trim()
    if (!text || isPending) return

    setInput('')
    setError(null)
    setIsPending(true)

    // Optimistic: add user message immediately
    const optimisticId = `optimistic-${Date.now()}`
    const userMsg: MessageItem = {
      message_id: optimisticId,
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    }
    setMessages((prev) => [...prev, userMsg])

    try {
      const reply = await sendChatMessage(userId, text)

      // Update conversation_id from first reply
      if (!conversationId) {
        setConversationId(reply.conversation_id)
      }

      const assistantMsg: MessageItem = {
        message_id: reply.message_id,
        role: 'assistant',
        content: reply.content,
        created_at: reply.created_at,
      }
      setMessages((prev) => [...prev, assistantMsg])
    } catch (err) {
      // Remove optimistic message and show error
      setMessages((prev) => prev.filter((m) => m.message_id !== optimisticId))
      setError(err instanceof Error ? err.message : 'Something went wrong. Please try again.')
    } finally {
      setIsPending(false)
      textareaRef.current?.focus()
    }
  }, [input, isPending, userId, conversationId])

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="flex flex-1 flex-col overflow-hidden rounded-xl border border-gray-200 bg-gray-50 shadow-sm">
      {/* Message list */}
      <div className="flex flex-1 flex-col overflow-y-auto">
        {isLoadingHistory ? (
          <div className="flex flex-1 items-center justify-center py-16">
            <Loader2 className="h-5 w-5 animate-spin text-gray-400" />
          </div>
        ) : (
          <MessageList messages={messages} />
        )}
        <div ref={bottomRef} />
      </div>

      {/* Error banner */}
      {error && (
        <div className="mx-4 mb-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 border border-red-200">
          {error}
        </div>
      )}

      {/* Pending indicator */}
      {isPending && (
        <div className="flex items-center gap-2 px-4 pb-2 text-xs text-gray-400">
          <Loader2 className="h-3 w-3 animate-spin" />
          <span>Assistant is thinking…</span>
        </div>
      )}

      {/* Input area */}
      <div className="border-t border-gray-200 bg-white px-4 py-3">
        <div className="flex items-end gap-2">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask me to add, list, complete, update, or delete tasks…"
            disabled={isPending}
            rows={1}
            className="flex-1 resize-none rounded-xl border border-gray-200 bg-gray-50 px-4 py-2.5 text-sm text-gray-900 placeholder-gray-400 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 disabled:opacity-50"
            style={{ maxHeight: '120px', minHeight: '44px' }}
            onInput={(e) => {
              const t = e.currentTarget
              t.style.height = 'auto'
              t.style.height = `${Math.min(t.scrollHeight, 120)}px`
            }}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isPending}
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm transition-colors hover:bg-blue-700 active:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-40"
            aria-label="Send message"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
        <p className="mt-1.5 text-center text-xs text-gray-400">
          Press Enter to send · Shift+Enter for new line
        </p>
      </div>
    </div>
  )
}
