'use client'

import { useState } from 'react'
import { sendCommand } from '@/lib/api'

interface CommandInputProps {
  onSuccess?: () => void
}

export default function CommandInput({ onSuccess }: CommandInputProps) {
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const [response, setResponse] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!message.trim() || loading) return

    setLoading(true)
    setError(null)
    setResponse(null)

    try {
      const result = await sendCommand(message)
      setResponse(result)
      setMessage('')
      if (onSuccess) {
        onSuccess()
      }
    } catch (err: any) {
      setError(err.message || 'Failed to process command')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <h2 className="text-xl font-semibold text-gray-800 mb-4">
        💬 Command Input
      </h2>
      
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <textarea
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Try: 'Schedule a meeting with Sarah next Tuesday at 2pm' or 'Send a follow-up email to john@example.com about the project'"
            className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none"
            rows={3}
            disabled={loading}
          />
        </div>
        
        <button
          type="submit"
          disabled={loading || !message.trim()}
          className="w-full bg-primary-600 text-white py-3 px-6 rounded-lg font-medium hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? 'Processing...' : 'Send Command'}
        </button>
      </form>

      {error && (
        <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-red-800 text-sm">❌ {error}</p>
        </div>
      )}

      {response && (
        <div className="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
          <p className="text-green-800 font-medium mb-2">
            ✅ {response.message}
          </p>
          {response.action && (
            <p className="text-green-700 text-sm">
              Action: <span className="font-semibold">{response.action}</span>
            </p>
          )}
        </div>
      )}
    </div>
  )
}
