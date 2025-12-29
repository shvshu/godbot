import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
const API_PREFIX = '/api/v1'

export const api = axios.create({
  baseURL: `${API_URL}${API_PREFIX}`,
  headers: {
    'Content-Type': 'application/json',
  },
})

export interface Persona {
  id: string
  name: string
  display_name: string
  cultural_origin: string
  time_period: string | null
  description: string | null
  avatar_url: string | null
  voice_config: any
  speech_patterns: string[]
  emotional_range: any
  usage_count: number
}

export interface ConversationSession {
  id: string
  user_id: string
  persona_id: string
  messages: any[]
  user_context: any
  persona_state: any
  turn_count: number
}

export const personasApi = {
  list: () => api.get<Persona[]>('/personas/'),
  get: (id: string) => api.get<Persona>(`/personas/${id}`),
}

export const conversationsApi = {
  create: (userId: string, personaId: string) =>
    api.post<ConversationSession>('/conversations/', {
      user_id: userId,
      persona_id: personaId,
    }),
  get: (sessionId: string) =>
    api.get<ConversationSession>(`/conversations/${sessionId}`),
  sendMessage: (sessionId: string, text: string) =>
    api.post(`/conversations/${sessionId}/message`, { text }),
}
