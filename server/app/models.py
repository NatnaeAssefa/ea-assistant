"""
Pydantic models for request/response validation
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime


class ActionType(str, Enum):
    """Types of actions the assistant can perform"""
    SCHEDULE = "schedule"
    EMAIL = "email"
    REMIND = "remind"
    UNKNOWN = "unknown"


class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    message: str = Field(..., description="User's natural language command")
    user_id: Optional[str] = Field(None, description="Optional user identifier")


class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    success: bool
    action: Optional[str] = None
    message: str
    data: Dict[str, Any] = Field(default_factory=dict)


class CalendarEvent(BaseModel):
    """Calendar event model"""
    id: Optional[str] = None
    summary: str
    start_time: datetime
    end_time: datetime
    attendees: List[str] = Field(default_factory=list)
    description: Optional[str] = None
    location: Optional[str] = None


class EmailLog(BaseModel):
    """Email log entry model"""
    timestamp: datetime
    recipient: str
    subject: str
    status: str
    message_id: Optional[str] = None
