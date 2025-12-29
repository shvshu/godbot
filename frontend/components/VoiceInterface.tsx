'use client'

import { useState, useRef, useEffect } from 'react'
import { Mic, MicOff, Send, Loader2 } from 'lucide-react'
import { motion } from 'framer-motion'

interface VoiceInterfaceProps {
  sessionId: string
  onNewMessage: (role: 'user' | 'assistant', content: string) => void
}

export default function VoiceInterface({
  sessionId,
  onNewMessage,
}: VoiceInterfaceProps) {
  const [isRecording, setIsRecording] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [textInput, setTextInput] = useState('')
  const [transcript, setTranscript] = useState('')
  const [audioLevel, setAudioLevel] = useState(0)

  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const wsRef = useRef<WebSocket | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)

  useEffect(() => {
    // Initialize WebSocket connection
    const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000'
    const ws = new WebSocket(`${WS_URL}/api/v1/conversations/ws/${sessionId}`)

    ws.onopen = () => {
      console.log('WebSocket connected')
    }

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)

      if (data.type === 'transcript') {
        setTranscript(data.content)
        onNewMessage('user', data.content)
      } else if (data.type === 'text' && data.final) {
        onNewMessage('assistant', data.content)
        setIsProcessing(false)
      } else if (data.type === 'audio' && data.final) {
        // Play audio
        playAudio(data.content)
        setIsProcessing(false)
      } else if (data.type === 'status') {
        console.log('Status:', data.content)
      }
    }

    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }

    ws.onclose = () => {
      console.log('WebSocket disconnected')
    }

    wsRef.current = ws

    return () => {
      ws.close()
    }
  }, [sessionId])

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })

      // Setup audio context for visualization
      const audioContext = new AudioContext()
      const source = audioContext.createMediaStreamSource(stream)
      const analyser = audioContext.createAnalyser()
      analyser.fftSize = 256

      source.connect(analyser)

      audioContextRef.current = audioContext
      analyserRef.current = analyser

      // Start visualizing audio level
      visualizeAudio()

      const mediaRecorder = new MediaRecorder(stream)
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' })

        // Convert to base64
        const reader = new FileReader()
        reader.readAsDataURL(audioBlob)
        reader.onloadend = () => {
          const base64Audio = reader.result?.toString().split(',')[1]

          if (base64Audio && wsRef.current?.readyState === WebSocket.OPEN) {
            setIsProcessing(true)
            wsRef.current.send(
              JSON.stringify({
                type: 'audio',
                data: base64Audio,
              })
            )
          }
        }

        // Stop audio context
        audioContextRef.current?.close()
        stream.getTracks().forEach((track) => track.stop())
      }

      mediaRecorder.start()
      setIsRecording(true)
    } catch (error) {
      console.error('Failed to start recording:', error)
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.stop()
      setIsRecording(false)
      setAudioLevel(0)
    }
  }

  const visualizeAudio = () => {
    if (!analyserRef.current) return

    const analyser = analyserRef.current
    const dataArray = new Uint8Array(analyser.frequencyBinCount)

    const updateLevel = () => {
      if (!isRecording) return

      analyser.getByteFrequencyData(dataArray)
      const average = dataArray.reduce((a, b) => a + b) / dataArray.length
      setAudioLevel(average / 255)

      requestAnimationFrame(updateLevel)
    }

    updateLevel()
  }

  const sendTextMessage = () => {
    if (!textInput.trim() || !wsRef.current) return

    setIsProcessing(true)
    onNewMessage('user', textInput)

    wsRef.current.send(
      JSON.stringify({
        type: 'text',
        data: textInput,
      })
    )

    setTextInput('')
  }

  const playAudio = (base64Audio: string) => {
    const audio = new Audio(`data:audio/mpeg;base64,${base64Audio}`)
    audio.play()
  }

  return (
    <div className="h-full flex flex-col bg-white/5 backdrop-blur-lg rounded-2xl border border-white/20 p-6">
      {/* Voice Controls */}
      <div className="flex-1 flex flex-col items-center justify-center">
        <motion.div
          className="relative"
          animate={{
            scale: isRecording ? 1 + audioLevel * 0.2 : 1,
          }}
        >
          <button
            onClick={isRecording ? stopRecording : startRecording}
            disabled={isProcessing}
            className={`w-32 h-32 rounded-full flex items-center justify-center transition-all ${
              isRecording
                ? 'bg-red-500 hover:bg-red-600'
                : 'bg-gradient-to-br from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600'
            } ${isProcessing ? 'opacity-50 cursor-not-allowed' : ''}`}
          >
            {isProcessing ? (
              <Loader2 className="w-12 h-12 text-white animate-spin" />
            ) : isRecording ? (
              <MicOff className="w-12 h-12 text-white" />
            ) : (
              <Mic className="w-12 h-12 text-white" />
            )}
          </button>

          {/* Audio level indicator */}
          {isRecording && (
            <motion.div
              className="absolute inset-0 rounded-full border-4 border-red-400"
              animate={{
                scale: 1 + audioLevel * 0.5,
                opacity: 0.5 + audioLevel * 0.5,
              }}
            />
          )}
        </motion.div>

        <p className="mt-6 text-white text-center">
          {isProcessing
            ? 'Processing...'
            : isRecording
            ? 'Recording... Click to stop'
            : 'Click to speak'}
        </p>

        {transcript && (
          <p className="mt-4 text-gray-400 text-sm text-center max-w-xs">
            Transcript: {transcript}
          </p>
        )}
      </div>

      {/* Text Input */}
      <div className="mt-6 pt-6 border-t border-white/20">
        <p className="text-sm text-gray-400 mb-2 text-center">Or type a message</p>
        <div className="flex gap-2">
          <input
            type="text"
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendTextMessage()}
            placeholder="Type your message..."
            disabled={isProcessing}
            className="flex-1 bg-white/10 border border-white/20 rounded-lg px-4 py-2 text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
          <button
            onClick={sendTextMessage}
            disabled={!textInput.trim() || isProcessing}
            className="bg-purple-500 hover:bg-purple-600 disabled:bg-gray-500 disabled:cursor-not-allowed rounded-lg px-4 py-2 text-white transition-colors"
          >
            <Send className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  )
}
