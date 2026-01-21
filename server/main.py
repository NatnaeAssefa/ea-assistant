"""
FastAPI Backend for AI Executive Assistant
Handles AI orchestration, calendar integration, and email automation
"""

from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import os
from pathlib import Path
from dotenv import load_dotenv

from app.ai_orchestrator import AIOrchestrator
from app.calendar_service import CalendarService
from app.email_service import EmailService
from app.models import ChatRequest, ChatResponse, ActionType

# Load .env file from the same directory as main.py
BASE_DIR = Path(__file__).parent.resolve()
env_path = BASE_DIR / '.env'
load_dotenv(dotenv_path=env_path)

app = FastAPI(
    title="AI Executive Assistant API",
    description="Automated scheduling, follow-ups, and reminders",
    version="1.0.0"
)

# CORS Configuration
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
try:
    ai_orchestrator = AIOrchestrator()
    print("✓ AI Orchestrator initialized")
except Exception as e:
    print(f"✗ Failed to initialize AI Orchestrator: {e}")
    raise

try:
    calendar_service = CalendarService()
    if calendar_service.service is not None:
        print("✓ Calendar Service initialized and authenticated")
    else:
        print("⚠ Calendar Service initialized but not authenticated")
        print("  Calendar features will not be available.")
except Exception as e:
    print(f"✗ Failed to initialize Calendar Service: {e}")
    print("  Calendar features will not be available. Please check your credentials.")
    # Create a dummy object to avoid AttributeError
    class DummyCalendarService:
        service = None
        def create_event(self, *args, **kwargs):
            raise RuntimeError("Calendar service is not available")
        def get_events(self, *args, **kwargs):
            raise RuntimeError("Calendar service is not available")
        def check_availability(self, *args, **kwargs):
            raise RuntimeError("Calendar service is not available")
    calendar_service = DummyCalendarService()

try:
    email_service = EmailService()
    print("✓ Email Service initialized")
except Exception as e:
    print(f"✗ Failed to initialize Email Service: {e}")
    raise


@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "healthy", "service": "AI Executive Assistant API"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Natural Language Processing endpoint
    Processes user commands and returns structured action plan
    """
    try:
        # Use Gemini to parse the user's intent
        parsed_intent = await ai_orchestrator.parse_user_intent(request.message)
        
        # Execute the action based on parsed intent
        result = await execute_action(parsed_intent)
        
        return ChatResponse(
            success=True,
            action=parsed_intent.get("action"),
            message=result.get("message", "Action completed successfully"),
            data=result.get("data", {})
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def execute_action(intent: Dict[str, Any]) -> Dict[str, Any]:
    """Execute the action specified in the parsed intent"""
    action = intent.get("action")
    
    if action == ActionType.SCHEDULE:
        # Create calendar event
        if calendar_service is None or calendar_service.service is None:
            raise HTTPException(
                status_code=503,
                detail="Calendar service is not available. Please check your Google Calendar credentials."
            )
        event_data = intent.get("entities", {})
        event = await calendar_service.create_event(
            summary=event_data.get("subject", "Meeting"),
            start_time=event_data.get("start_time"),
            end_time=event_data.get("end_time"),
            attendees=event_data.get("attendees", []),
            description=event_data.get("description", "")
        )
        return {
            "message": f"Meeting scheduled: {event.get('summary', 'Event')}",
            "data": {"event_id": event.get("id"), "event": event}
        }
    
    elif action == ActionType.EMAIL:
        # Send email via SendGrid
        email_data = intent.get("entities", {})
        recipient = email_data.get("recipient_email")
        subject = email_data.get("subject", "Follow-up")
        body = email_data.get("body", "")
        
        # Generate default body if not provided
        if not body or not body.strip():
            # Create a professional default email body
            body = f"""Hello,

This is a follow-up email as requested.

Best regards,
AI Executive Assistant"""
        
        result = await email_service.send_email(
            to_email=recipient,
            subject=subject,
            body=body,
            is_html=email_data.get("is_html", False)
        )
        return {
            "message": f"Email sent to {recipient}",
            "data": {"email_id": result.get("message_id")}
        }
    
    elif action == ActionType.REMIND:
        # Schedule a reminder (create calendar event with reminder)
        if calendar_service is None or calendar_service.service is None:
            raise HTTPException(
                status_code=503,
                detail="Calendar service is not available. Please check your Google Calendar credentials."
            )
        reminder_data = intent.get("entities", {})
        event = await calendar_service.create_event(
            summary=f"Reminder: {reminder_data.get('subject', 'Task')}",
            start_time=reminder_data.get("reminder_time"),
            end_time=reminder_data.get("reminder_time"),
            description=reminder_data.get("description", ""),
            reminders={"useDefault": False, "overrides": [{"method": "email", "minutes": 15}]}
        )
        return {
            "message": f"Reminder set for {reminder_data.get('subject', 'Task')}",
            "data": {"event_id": event.get("id")}
        }
    
    else:
        return {
            "message": "Action not recognized",
            "data": {}
        }


@app.get("/api/calendar/events")
async def get_events(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    max_results: int = 10
):
    """Get calendar events"""
    if calendar_service is None or calendar_service.service is None:
        raise HTTPException(
            status_code=503,
            detail="Calendar service is not available. Please check your Google Calendar credentials."
        )
    try:
        events = await calendar_service.get_events(
            start_date=start_date,
            end_date=end_date,
            max_results=max_results
        )
        return {"success": True, "events": events}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/calendar/availability")
async def check_availability(
    start_time: str,
    end_time: str
):
    """Check calendar availability for a time slot"""
    if calendar_service is None or calendar_service.service is None:
        raise HTTPException(
            status_code=503,
            detail="Calendar service is not available. Please check your Google Calendar credentials."
        )
    try:
        is_available = await calendar_service.check_availability(
            start_time=start_time,
            end_time=end_time
        )
        return {"success": True, "available": is_available}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/emails/log")
async def get_email_log(limit: int = 50):
    """Get email sending log"""
    try:
        logs = await email_service.get_email_log(limit=limit)
        return {"success": True, "logs": logs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/cron/daily-digest")
async def daily_digest(
    x_cron_secret: Optional[str] = Header(None, alias="X-Cron-Secret")
):
    """
    Proactive automation endpoint for GCP Cloud Scheduler
    Checks upcoming tasks and sends summary email
    """
    # Verify cron secret for security
    cron_secret = os.getenv("CRON_SECRET_KEY")
    if cron_secret and x_cron_secret != cron_secret:
        raise HTTPException(status_code=403, detail="Invalid cron secret")
    
    try:
        if calendar_service is None or calendar_service.service is None:
            raise HTTPException(
                status_code=503,
                detail="Calendar service is not available. Please check your Google Calendar credentials."
            )
        # Get upcoming events (next 24 hours)
        tomorrow = (datetime.now() + timedelta(days=1)).isoformat()
        events = await calendar_service.get_events(
            start_date=datetime.now().isoformat(),
            end_date=tomorrow,
            max_results=20
        )
        
        # Generate digest email
        digest_content = email_service.generate_daily_digest(events)
        
        # Send digest (you can configure recipient in env)
        recipient = os.getenv("FROM_EMAIL", "user@example.com")
        result = await email_service.send_email(
            to_email=recipient,
            subject="Daily Digest - Upcoming Tasks",
            body=digest_content,
            is_html=True
        )
        
        return {
            "success": True,
            "message": "Daily digest sent",
            "events_count": len(events),
            "email_id": result.get("message_id")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=True
    )
