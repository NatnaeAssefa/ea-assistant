'use client'

import { format } from 'date-fns'

interface Event {
  id: string
  summary: string
  start: string
  end: string
  description?: string
  location?: string
  attendees?: string[]
  status?: string
}

interface EventsListProps {
  events: Event[]
  loading: boolean
}

export default function EventsList({ events, loading }: EventsListProps) {
  if (loading) {
    return (
      <div className="text-center py-8 text-gray-500">
        Loading events...
      </div>
    )
  }

  if (events.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        No upcoming events scheduled.
      </div>
    )
  }

  const formatDateTime = (dateTimeStr: string) => {
    try {
      const date = new Date(dateTimeStr)
      return format(date, 'MMM d, yyyy h:mm a')
    } catch {
      return dateTimeStr
    }
  }

  return (
    <div className="space-y-3 max-h-96 overflow-y-auto">
      {events.map((event) => (
        <div
          key={event.id}
          className="border-l-4 border-primary-500 bg-gray-50 p-4 rounded-r-lg hover:shadow-md transition-shadow"
        >
          <div className="flex justify-between items-start mb-2">
            <h3 className="font-semibold text-gray-900">{event.summary}</h3>
            {event.status && (
              <span className="text-xs px-2 py-1 bg-blue-100 text-blue-800 rounded">
                {event.status}
              </span>
            )}
          </div>
          
          <div className="text-sm text-gray-600 space-y-1">
            <p>🕐 {formatDateTime(event.start)} - {formatDateTime(event.end)}</p>
            
            {event.location && (
              <p>📍 {event.location}</p>
            )}
            
            {event.description && (
              <p className="mt-2 text-gray-700">{event.description}</p>
            )}
            
            {event.attendees && event.attendees.length > 0 && (
              <p className="mt-2">
                👥 <span className="font-medium">Attendees:</span>{' '}
                {event.attendees.join(', ')}
              </p>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
