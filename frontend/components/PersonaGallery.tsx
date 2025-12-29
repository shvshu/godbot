'use client'

import { useQuery } from '@tanstack/react-query'
import { personasApi, conversationsApi } from '@/lib/api'
import { motion } from 'framer-motion'
import { Sparkles, Globe, Clock } from 'lucide-react'
import { useState } from 'react'

interface PersonaGalleryProps {
  onPersonaSelect: (personaId: string, sessionId: string) => void
}

export default function PersonaGallery({ onPersonaSelect }: PersonaGalleryProps) {
  const [selectedPersona, setSelectedPersona] = useState<string | null>(null)

  const { data: personas, isLoading } = useQuery({
    queryKey: ['personas'],
    queryFn: async () => {
      const response = await personasApi.list()
      return response.data
    },
  })

  const handleSelect = async (personaId: string) => {
    setSelectedPersona(personaId)

    try {
      // Create a new session
      const userId = localStorage.getItem('userId') || `user_${Date.now()}`
      localStorage.setItem('userId', userId)

      const response = await conversationsApi.create(userId, personaId)
      onPersonaSelect(personaId, response.data.id)
    } catch (error) {
      console.error('Failed to create session:', error)
      setSelectedPersona(null)
    }
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-white text-2xl">Loading personas...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen py-12 px-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="text-center mb-16">
          <motion.h1
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-6xl font-bold text-white mb-4"
          >
            Voice Persona System
          </motion.h1>
          <motion.p
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="text-xl text-purple-200"
          >
            Speak with historical figures, gods, and deities
          </motion.p>
        </div>

        {/* Persona Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {personas?.map((persona, index) => (
            <motion.div
              key={persona.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => handleSelect(persona.id)}
              className={`bg-white/10 backdrop-blur-lg rounded-2xl p-6 cursor-pointer border-2 transition-all ${
                selectedPersona === persona.id
                  ? 'border-purple-400'
                  : 'border-transparent hover:border-purple-300'
              }`}
            >
              {/* Avatar */}
              <div className="w-24 h-24 mx-auto mb-4 rounded-full bg-gradient-to-br from-purple-400 to-pink-400 flex items-center justify-center">
                <Sparkles className="w-12 h-12 text-white" />
              </div>

              {/* Name */}
              <h2 className="text-2xl font-bold text-white text-center mb-2">
                {persona.display_name}
              </h2>

              {/* Origin */}
              <div className="flex items-center justify-center gap-2 text-purple-200 mb-2">
                <Globe className="w-4 h-4" />
                <span className="text-sm">{persona.cultural_origin}</span>
              </div>

              {/* Time Period */}
              {persona.time_period && (
                <div className="flex items-center justify-center gap-2 text-purple-200 mb-4">
                  <Clock className="w-4 h-4" />
                  <span className="text-sm">{persona.time_period}</span>
                </div>
              )}

              {/* Description */}
              {persona.description && (
                <p className="text-gray-300 text-sm text-center line-clamp-3">
                  {persona.description}
                </p>
              )}

              {/* Stats */}
              <div className="mt-4 pt-4 border-t border-white/20 text-center">
                <span className="text-xs text-purple-300">
                  {persona.usage_count} conversations
                </span>
              </div>
            </motion.div>
          ))}
        </div>

        {/* Empty State */}
        {personas?.length === 0 && (
          <div className="text-center text-white">
            <p className="text-xl">No personas available yet.</p>
            <p className="text-gray-400 mt-2">
              Add personas to start conversations.
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
