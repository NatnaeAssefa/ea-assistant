/**
 * API client for communicating with the FastAPI backend
 */

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface ChatResponse {
  success: boolean
  action?: string
  message: string
  data?: any
}

export interface EventsResponse {
  success: boolean
  events: any[]
}

export interface EmailLogResponse {
  success: boolean
  logs: any[]
}

/**
 * Send a natural language command to the AI assistant
 */
export async function sendCommand(message: string): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/api/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ message }),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Fetch calendar events
 */
export async function fetchEvents(
  startDate?: string,
  endDate?: string,
  maxResults: number = 10
): Promise<EventsResponse> {
  const params = new URLSearchParams()
  if (startDate) params.append('start_date', startDate)
  if (endDate) params.append('end_date', endDate)
  params.append('max_results', maxResults.toString())

  const response = await fetch(`${API_URL}/api/calendar/events?${params}`)

  if (!response.ok) {
    throw new Error(`Failed to fetch events: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Check calendar availability
 */
export async function checkAvailability(
  startTime: string,
  endTime: string
): Promise<{ success: boolean; available: boolean }> {
  const params = new URLSearchParams()
  params.append('start_time', startTime)
  params.append('end_time', endTime)

  const response = await fetch(`${API_URL}/api/calendar/availability?${params}`)

  if (!response.ok) {
    throw new Error(`Failed to check availability: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Fetch email log
 */
export async function fetchEmailLog(limit: number = 50): Promise<EmailLogResponse> {
  const response = await fetch(`${API_URL}/api/emails/log?limit=${limit}`)

  if (!response.ok) {
    throw new Error(`Failed to fetch email log: ${response.statusText}`)
  }

  return response.json()
}
