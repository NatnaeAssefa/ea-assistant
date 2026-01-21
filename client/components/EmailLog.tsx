'use client'

import { format } from 'date-fns'

interface EmailLogEntry {
  timestamp: string
  recipient: string
  subject: string
  status: string
  message_id?: string
  error?: string
}

interface EmailLogProps {
  logs: EmailLogEntry[]
  loading: boolean
}

export default function EmailLog({ logs, loading }: EmailLogProps) {
  if (loading) {
    return (
      <div className="text-center py-8 text-gray-500">
        Loading email logs...
      </div>
    )
  }

  if (logs.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        No email activity yet.
      </div>
    )
  }

  const formatTimestamp = (timestamp: string) => {
    try {
      const date = new Date(timestamp)
      return format(date, 'MMM d, yyyy h:mm a')
    } catch {
      return timestamp
    }
  }

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'sent':
        return 'bg-green-100 text-green-800'
      case 'failed':
      case 'error':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  return (
    <div className="space-y-3 max-h-96 overflow-y-auto">
      {logs.map((log, index) => (
        <div
          key={index}
          className="border-l-4 border-gray-300 bg-gray-50 p-4 rounded-r-lg hover:shadow-md transition-shadow"
        >
          <div className="flex justify-between items-start mb-2">
            <div className="flex-1">
              <h3 className="font-semibold text-gray-900 text-sm">
                {log.subject}
              </h3>
              <p className="text-xs text-gray-600 mt-1">
                To: {log.recipient}
              </p>
            </div>
            <span className={`text-xs px-2 py-1 rounded ${getStatusColor(log.status)}`}>
              {log.status}
            </span>
          </div>
          
          <div className="text-xs text-gray-500 mt-2">
            <p>🕐 {formatTimestamp(log.timestamp)}</p>
            {log.message_id && (
              <p className="mt-1 font-mono text-xs">ID: {log.message_id.substring(0, 8)}...</p>
            )}
            {log.error && (
              <p className="mt-1 text-red-600">Error: {log.error}</p>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
