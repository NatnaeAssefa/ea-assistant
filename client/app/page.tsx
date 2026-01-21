'use client'

import { useState, useEffect } from 'react'
import CommandInput from '@/components/CommandInput'
import EventsList from '@/components/EventsList'
import EmailLog from '@/components/EmailLog'
import { fetchEvents, fetchEmailLog } from '@/lib/api'

export default function Home() {
  const [events, setEvents] = useState<any[]>([])
  const [emailLogs, setEmailLogs] = useState<any[]>([])
  const [loading, setLoading] = useState(false)

  const loadData = async () => {
    setLoading(true)
    try {
      const [eventsData, emailsData] = await Promise.all([
        fetchEvents(),
        fetchEmailLog()
      ])
      setEvents(eventsData.events || [])
      setEmailLogs(emailsData.logs || [])
    } catch (error) {
      console.error('Error loading data:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
    // Refresh data every 30 seconds
    const interval = setInterval(loadData, 30000)
    return () => clearInterval(interval)
  }, [])

  const handleCommandSuccess = () => {
    // Reload data after successful command
    loadData()
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8 max-w-7xl">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            AI Executive Assistant
          </h1>
          <p className="text-gray-600">
            Automate scheduling, follow-ups, and reminders with natural language
          </p>
        </div>

        {/* Command Input */}
        <div className="mb-8">
          <CommandInput onSuccess={handleCommandSuccess} />
        </div>

        {/* Dashboard Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Calendar Events */}
          <div className="bg-white rounded-lg shadow-lg p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-2xl font-semibold text-gray-800">
                📅 Upcoming Events
              </h2>
              <button
                onClick={loadData}
                disabled={loading}
                className="text-sm text-primary-600 hover:text-primary-700 disabled:opacity-50"
              >
                {loading ? 'Loading...' : 'Refresh'}
              </button>
            </div>
            <EventsList events={events} loading={loading} />
          </div>

          {/* Email Log */}
          <div className="bg-white rounded-lg shadow-lg p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-2xl font-semibold text-gray-800">
                📧 Email Activity
              </h2>
              <button
                onClick={loadData}
                disabled={loading}
                className="text-sm text-primary-600 hover:text-primary-700 disabled:opacity-50"
              >
                {loading ? 'Loading...' : 'Refresh'}
              </button>
            </div>
            <EmailLog logs={emailLogs} loading={loading} />
          </div>
        </div>
      </div>
    </main>
  )
}
