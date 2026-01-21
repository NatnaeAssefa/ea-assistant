"""
SendGrid Email Service - Handles email operations
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, Content
import requests
from app.path_utils import resolve_path


class EmailService:
    """Service for SendGrid email operations"""
    
    def __init__(self):
        api_key = os.getenv("SENDGRID_API_KEY")
        if not api_key:
            raise ValueError("SENDGRID_API_KEY environment variable is required")
        
        self.api_key = api_key
        self.sendgrid_client = SendGridAPIClient(api_key)
        self.from_email = os.getenv("FROM_EMAIL", "assistant@example.com")
        
        # Local log file path (fallback when SendGrid API isn't available)
        self.log_file_path = resolve_path("email_log.json")
        self._ensure_log_file_exists()
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        is_html: bool = False
    ) -> Dict[str, Any]:
        """
        Send an email via SendGrid
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body: Email body content
            is_html: Whether body is HTML
            
        Returns:
            Dictionary with message_id and status
        """
        try:
            # Validate inputs
            if not to_email or not to_email.strip():
                raise ValueError("Recipient email address is required")
            if not self.from_email or not self.from_email.strip():
                raise ValueError("From email address is required")
            
            # Ensure body is not empty (should be handled by caller, but double-check)
            if not body or not body.strip():
                # Generate a minimal default body if somehow empty
                body = "This is an automated message from your AI Executive Assistant."
            
            # Create email message with proper SendGrid format
            # SendGrid Mail accepts to_emails as string, Email object, or list
            message = Mail(
                from_email=Email(self.from_email.strip()),
                to_emails=to_email.strip(),
                subject=subject or "No Subject",
            )
            
            # Add content based on type (SendGrid requires at least one content)
            if is_html:
                message.add_content(Content("text/html", body.strip()))
            else:
                message.add_content(Content("text/plain", body.strip()))
            
            # Send email
            response = self.sendgrid_client.send(message)
            
            # Get message ID from response headers
            message_id = response.headers.get("X-Message-Id")
            status = "sent" if response.status_code in [200, 202] else "failed"
            
            # Log email locally (fallback for when API isn't available)
            self._log_email_locally(
                recipient=to_email,
                subject=subject,
                status=status,
                message_id=message_id,
                status_code=response.status_code
            )
            
            return {
                "message_id": message_id,
                "status": status,
                "status_code": response.status_code
            }
            
        except Exception as e:
            # Log failed email locally
            self._log_email_locally(
                recipient=to_email,
                subject=subject,
                status="error",
                message_id=None,
                error=str(e)
            )
            print(f"Error sending email: {e}")
            raise Exception(f"Failed to send email: {str(e)}")
    
    def _ensure_log_file_exists(self):
        """Ensure the log file exists"""
        if not os.path.exists(self.log_file_path):
            with open(self.log_file_path, 'w') as f:
                json.dump([], f)
    
    def _log_email_locally(self, recipient: str, subject: str, status: str, 
                           message_id: Optional[str] = None, 
                           status_code: Optional[int] = None,
                           error: Optional[str] = None):
        """Log email to local JSON file"""
        try:
            # Read existing logs
            if os.path.exists(self.log_file_path):
                with open(self.log_file_path, 'r') as f:
                    logs = json.load(f)
            else:
                logs = []
            
            # Add new log entry
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "recipient": recipient,
                "subject": subject,
                "status": status,
                "message_id": message_id,
                "status_code": status_code,
            }
            if error:
                log_entry["error"] = error
            
            logs.append(log_entry)
            
            # Keep only last 1000 entries to prevent file from growing too large
            logs = logs[-1000:]
            
            # Write back to file
            with open(self.log_file_path, 'w') as f:
                json.dump(logs, f, indent=2)
                
        except Exception as e:
            print(f"Warning: Failed to log email locally: {e}")
    
    async def get_email_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get email sending log from SendGrid Email Activity API
        
        Args:
            limit: Maximum number of log entries to return (max 1000)
            
        Returns:
            List of email log entries with status, timestamps, and metadata
        """
        try:
            # Use the API key stored in the instance
            # Set up headers with proper authorization
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            # Build query to filter by sender email
            # Filter emails sent from our configured from_email address
            # Escape quotes in email if needed
            from_email_escaped = self.from_email.replace('"', '\\"')
            query = f'from_email="{from_email_escaped}"'
            
            # Set limit (max 1000 per SendGrid API)
            limit = min(limit, 1000)
            
            # Make API request to SendGrid Email Activity API
            url = 'https://api.sendgrid.com/v3/messages'
            params = {
                'query': query,
                'limit': limit
            }
            
            # Debug: Print request details (remove in production)
            print(f"SendGrid API Request: {url}")
            print(f"Query: {query}")
            
            response = requests.get(url, headers=headers, params=params)
            
            # Handle different response codes
            if response.status_code == 400:
                error_data = response.json() if response.text else {}
                errors = error_data.get('errors', [])
                error_msg = errors[0].get('message', response.text) if errors else response.text
                print(f"SendGrid API error 400: {error_msg}")
                print("Note: Email Activity API requires a paid add-on.")
                print("Falling back to local email log...")
                # Fall back to local log
                return self._get_local_email_log(limit)
            
            if response.status_code == 403:
                print("Warning: SendGrid Email Activity API access forbidden.")
                print("This may require the 'Additional Email Activity History' add-on.")
                print("Falling back to local email log...")
                return self._get_local_email_log(limit)
            
            if response.status_code != 200:
                error_msg = f"SendGrid API error {response.status_code}: {response.text}"
                print(f"Error fetching email logs: {error_msg}")
                print("Falling back to local email log...")
                # Fall back to local log on any error
                return self._get_local_email_log(limit)
            
            # Parse response
            data = response.json()
            messages = data.get('messages', [])
            
            # Format log entries to match expected structure
            log_entries = []
            for msg in messages:
                # Extract relevant information from SendGrid message data
                # SendGrid returns messages with various fields
                log_entry = {
                    "timestamp": msg.get('last_event_time') or msg.get('created', ''),
                    "recipient": msg.get('to_email', ''),
                    "subject": msg.get('subject', 'No Subject'),
                    "status": self._map_sendgrid_status(msg),
                    "message_id": msg.get('msg_id') or msg.get('message_id', ''),
                    "from_email": msg.get('from_email', self.from_email),
                    "events": msg.get('events', []),  # Delivery, open, click events
                }
                log_entries.append(log_entry)
            
            # Sort by timestamp (most recent first)
            log_entries.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            
            return log_entries[:limit]
            
        except requests.exceptions.RequestException as e:
            print(f"Network error fetching email logs from SendGrid: {e}")
            print("Falling back to local email log...")
            return self._get_local_email_log(limit)
        except Exception as e:
            print(f"Error fetching email logs from SendGrid: {e}")
            print("Falling back to local email log...")
            return self._get_local_email_log(limit)
    
    def _get_local_email_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get email log from local JSON file (fallback when SendGrid API isn't available)
        
        Args:
            limit: Maximum number of log entries to return
            
        Returns:
            List of email log entries
        """
        try:
            if not os.path.exists(self.log_file_path):
                return []
            
            with open(self.log_file_path, 'r') as f:
                logs = json.load(f)
            
            # Sort by timestamp (most recent first) and return limited results
            logs.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            return logs[:limit]
            
        except Exception as e:
            print(f"Error reading local email log: {e}")
            return []
    
    def _map_sendgrid_status(self, msg: Dict[str, Any]) -> str:
        """
        Map SendGrid message status to our status format
        
        Args:
            msg: SendGrid message dictionary
            
        Returns:
            Status string: 'sent', 'delivered', 'opened', 'bounced', 'failed', etc.
        """
        # Check events to determine status
        events = msg.get('events', [])
        if not events:
            return 'sent'  # Default if no events
        
        # Get the most recent event type
        # Common event types: processed, delivered, opened, clicked, bounce, dropped, deferred, etc.
        latest_event = events[-1] if events else {}
        event_type = latest_event.get('event', 'processed')
        
        # Map SendGrid event types to our status
        status_map = {
            'processed': 'sent',
            'delivered': 'delivered',
            'open': 'opened',
            'click': 'clicked',
            'bounce': 'bounced',
            'dropped': 'failed',
            'deferred': 'pending',
            'spamreport': 'spam',
            'unsubscribe': 'unsubscribed',
        }
        
        return status_map.get(event_type, 'sent')
    
    def generate_daily_digest(self, events: List[Dict[str, Any]]) -> str:
        """
        Generate HTML content for daily digest email
        
        Args:
            events: List of upcoming calendar events
            
        Returns:
            HTML string for email body
        """
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
                .container { max-width: 600px; margin: 0 auto; padding: 20px; }
                h1 { color: #2c3e50; }
                .event { background: #f8f9fa; padding: 15px; margin: 10px 0; border-left: 4px solid #3498db; }
                .event-title { font-weight: bold; font-size: 1.1em; color: #2c3e50; }
                .event-time { color: #7f8c8d; font-size: 0.9em; }
                .event-details { margin-top: 5px; color: #555; }
                .no-events { color: #7f8c8d; font-style: italic; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📅 Daily Digest - Upcoming Tasks</h1>
                <p>Here's your schedule for the next 24 hours:</p>
        """
        
        if not events:
            html += '<p class="no-events">No upcoming events scheduled.</p>'
        else:
            for event in events:
                start_time = event.get('start', '')
                end_time = event.get('end', '')
                summary = event.get('summary', 'No Title')
                description = event.get('description', '')
                location = event.get('location', '')
                attendees = event.get('attendees', [])
                
                html += f"""
                <div class="event">
                    <div class="event-title">{summary}</div>
                    <div class="event-time">🕐 {start_time} - {end_time}</div>
                """
                
                if location:
                    html += f'<div class="event-details">📍 {location}</div>'
                
                if description:
                    html += f'<div class="event-details">{description}</div>'
                
                if attendees:
                    html += f'<div class="event-details">👥 Attendees: {", ".join(attendees)}</div>'
                
                html += '</div>'
        
        html += """
                <p style="margin-top: 30px; color: #7f8c8d; font-size: 0.9em;">
                    This is an automated digest from your AI Executive Assistant.
                </p>
            </div>
        </body>
        </html>
        """
        
        return html
