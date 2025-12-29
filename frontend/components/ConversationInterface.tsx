'use client'

import { useState, useEffect, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { personasApi } from '@/lib/api'
import { ArrowLeft } from 'lucide-react'
import VoiceInterface from './VoiceInterface'
import ConversationDisplay from './ConversationDisplay'

interface ConversationInterfaceProps {
  sessionId: string
  personaId: string
  onBack: () => void
}

export default function ConversationInterface({
  sessionId,
  personaId,
  onBack,
}: ConversationInterfaceProps) {
  const [messages, setMessages] = useState<any[]>([])

  const { data: persona } = useQuery({
    queryKey: ['persona', personaId],
    queryFn: async () => {
      const response = await personasApi.get(personaId)
      return response.data
    },
  })

  const handleNewMessage = (role: 'user' | 'assistant', content: string) => {
    setMessages((prev) => [
      ...prev,
      {
        role,
        content,
        timestamp: new Date().toISOString(),
      },
    ])
  }

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="bg-white/10 backdrop-blur-lg border-b border-white/20 p-4">
        <div className="max-w-7xl mx-auto flex items-center gap-4">
          <button
            onClick={onBack}
            className="p-2 rounded-lg hover:bg-white/10 transition-colors"
          >
            <ArrowLeft className="w-6 h-6 text-white" />
          </button>

          <div className="flex-1">
            <h1 className="text-2xl font-bold text-white">
              {persona?.display_name}
            </h1>
            <p className="text-sm text-purple-200">
              {persona?.cultural_origin}
            </p>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 flex flex-col lg:flex-row max-w-7xl mx-auto w-full">
        {/* Conversation Display */}
        <div className="flex-1 p-4">
          <ConversationDisplay messages={messages} persona={persona} />
        </div>

        {/* Voice Interface */}
        <div className="lg:w-96 p-4">
          <VoiceInterface
            sessionId={sessionId}
            onNewMessage={handleNewMessage}
          />
        </div>
      </div>
    </div>
  )
}
