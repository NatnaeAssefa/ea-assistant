"""
Google Calendar Service - Handles calendar operations
"""

import os
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.path_utils import ensure_absolute_path

# Google Calendar API scopes
SCOPES = ['https://www.googleapis.com/auth/calendar']


class CalendarService:
    """Service for Google Calendar operations"""
    
    def __init__(self):
        # Get file paths from environment or use defaults
        credentials_file = os.getenv("GOOGLE_CALENDAR_CREDENTIALS_FILE", "credentials.json")
        token_file = os.getenv("GOOGLE_CALENDAR_TOKEN_FILE", "token.json")
        
        # Resolve paths relative to main.py location
        self.credentials_file = ensure_absolute_path(credentials_file)
        self.token_file = ensure_absolute_path(token_file)
        self.calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary")
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Calendar API"""
        creds = None
        
        try:
            # Load existing token
            if os.path.exists(self.token_file):
                try:
                    creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
                    print(f"Loaded existing credentials from {self.token_file}")
                except Exception as e:
                    print(f"Error loading credentials: {e}")
                    creds = None
            
            # If no valid credentials, get new ones
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    try:
                        print("Refreshing expired credentials...")
                        creds.refresh(Request())
                        print("Credentials refreshed successfully")
                    except Exception as e:
                        print(f"Error refreshing credentials: {e}")
                        creds = None
                
                if not creds:
                    if not os.path.exists(self.credentials_file):
                        from app.path_utils import get_base_dir
                        base_dir = get_base_dir()
                        raise FileNotFoundError(
                            f"Credentials file not found: {self.credentials_file}\n"
                            f"Expected location: {base_dir / 'credentials.json'}\n"
                            f"Current working directory: {os.getcwd()}\n"
                            "Please download OAuth2 credentials from Google Cloud Console "
                            f"and place them at: {base_dir / 'credentials.json'}"
                        )
                    
                    print("Starting OAuth flow to get new credentials...")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_file, SCOPES
                    )
                    # Use port 8080 for consistent redirect URI
                    creds = flow.run_local_server(port=8080)
                    print("OAuth flow completed successfully")
                
                # Save credentials for next run
                if creds:
                    with open(self.token_file, 'w') as token:
                        token.write(creds.to_json())
                    print(f"Credentials saved to {self.token_file}")
            
            # Build the Calendar API service
            if creds:
                print("Building Google Calendar API service...")
                self.service = build('calendar', 'v3', credentials=creds)
                print("Google Calendar API service initialized successfully")
            else:
                raise ValueError("Failed to obtain valid credentials for Google Calendar API")
                
        except Exception as e:
            error_msg = f"Failed to authenticate with Google Calendar API: {str(e)}"
            print(f"ERROR: {error_msg}")
            self.service = None
            raise RuntimeError(error_msg) from e
    
    def _ensure_service_initialized(self):
        """Ensure the Google Calendar service is initialized"""
        if self.service is None:
            raise RuntimeError(
                "Google Calendar service is not initialized. "
                "Authentication may have failed. Please check your credentials."
            )
    
    async def create_event(
        self,
        summary: str,
        start_time: str,
        end_time: Optional[str] = None,
        attendees: List[str] = None,
        description: str = "",
        location: str = "",
        reminders: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a calendar event
        
        Args:
            summary: Event title
            start_time: ISO 8601 datetime string
            end_time: ISO 8601 datetime string (defaults to 1 hour after start)
            attendees: List of email addresses
            description: Event description
            location: Event location
            reminders: Reminder configuration
            
        Returns:
            Created event dictionary
        """
        # Ensure service is initialized
        self._ensure_service_initialized()
        
        # Capture all arguments
        args = locals().copy()
        
        # Optional: Remove 'self' so it's easier to read
        args.pop('self', None)
        
        print(f"Creating calendar event with arguments: {args}")
        try:
            # Parse start time
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            
            # Default end time to 1 hour after start if not provided
            if end_time:
                end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            else:
                end_dt = start_dt + timedelta(hours=1)
            
            # Build event body
            event = {
                'summary': summary,
                'description': description,
                'location': location,
                'start': {
                    'dateTime': start_dt.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': end_dt.isoformat(),
                    'timeZone': 'UTC',
                },
            }
            
            # Add attendees
            if attendees:
                event['attendees'] = [{'email': email} for email in attendees]
            
            # Add reminders
            if reminders:
                event['reminders'] = reminders
            else:
                event['reminders'] = {
                    'useDefault': True,
                }
            
            # Create event
            created_event = self.service.events().insert(
                calendarId=self.calendar_id,
                body=event,
                sendUpdates='all' if attendees else 'none'
            ).execute()
            
            return created_event
            
        except HttpError as e:
            print(f"Error creating calendar event: {e}")
            raise Exception(f"Failed to create calendar event: {str(e)}")
        except Exception as e:
            print(f"Unexpected error: {e}")
            raise
    
    async def get_events(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get calendar events
        
        Args:
            start_date: ISO 8601 datetime string (defaults to now)
            end_date: ISO 8601 datetime string (defaults to 7 days from now)
            max_results: Maximum number of events to return
            
        Returns:
            List of event dictionaries
        """
        # Ensure service is initialized
        self._ensure_service_initialized()
        
        try:
            # Default time range
            if not start_date:
                start_date = datetime.utcnow().isoformat() + 'Z'
            else:
                # Ensure timezone
                if not start_date.endswith('Z') and '+' not in start_date:
                    start_date = start_date + 'Z'
            
            if not end_date:
                end_date = (datetime.utcnow() + timedelta(days=7)).isoformat() + 'Z'
            else:
                if not end_date.endswith('Z') and '+' not in end_date:
                    end_date = end_date + 'Z'
            
            # Fetch events
            events_result = self.service.events().list(
                calendarId=self.calendar_id,
                timeMin=start_date,
                timeMax=end_date,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            # Format events for response
            formatted_events = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                
                formatted_events.append({
                    'id': event.get('id'),
                    'summary': event.get('summary', 'No Title'),
                    'start': start,
                    'end': end,
                    'description': event.get('description', ''),
                    'location': event.get('location', ''),
                    'attendees': [a.get('email') for a in event.get('attendees', [])],
                    'status': event.get('status', 'confirmed')
                })
            
            return formatted_events
            
        except HttpError as e:
            print(f"Error fetching calendar events: {e}")
            raise Exception(f"Failed to fetch calendar events: {str(e)}")
        except Exception as e:
            print(f"Unexpected error: {e}")
            raise
    
    async def check_availability(
        self,
        start_time: str,
        end_time: str
    ) -> bool:
        """
        Check if a time slot is available
        
        Args:
            start_time: ISO 8601 datetime string
            end_time: ISO 8601 datetime string
            
        Returns:
            True if available, False if busy
        """
        # Ensure service is initialized
        self._ensure_service_initialized()
        
        try:
            # Get events in the time range
            events = await self.get_events(
                start_date=start_time,
                end_date=end_time,
                max_results=50
            )
            
            # Check for conflicts
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            
            for event in events:
                event_start = datetime.fromisoformat(
                    event['start'].replace('Z', '+00:00')
                )
                event_end = datetime.fromisoformat(
                    event['end'].replace('Z', '+00:00')
                )
                
                # Check for overlap
                if not (end_dt <= event_start or start_dt >= event_end):
                    return False  # Conflict found
            
            return True  # No conflicts
            
        except Exception as e:
            print(f"Error checking availability: {e}")
            # Default to available on error
            return True
