'use client'

import { useState } from 'react'
import PersonaGallery from '@/components/PersonaGallery'
import ConversationInterface from '@/components/ConversationInterface'

export default function Home() {
  const [selectedPersona, setSelectedPersona] = useState<string | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)

  const handlePersonaSelect = (personaId: string, newSessionId: string) => {
    setSelectedPersona(personaId)
    setSessionId(newSessionId)
  }

  const handleBack = () => {
    setSelectedPersona(null)
    setSessionId(null)
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      {!selectedPersona || !sessionId ? (
        <PersonaGallery onPersonaSelect={handlePersonaSelect} />
      ) : (
        <ConversationInterface
          sessionId={sessionId}
          personaId={selectedPersona}
          onBack={handleBack}
        />
      )}
    </main>
  )
}
