"""
AI Orchestrator - Handles Gemini API interactions and intent parsing
"""

import os
import json
import google.generativeai as genai
from typing import Dict, Any
from datetime import datetime
from dateutil import parser as date_parser

from app.models import ActionType


class AIOrchestrator:
    """Orchestrates AI interactions using Gemini 1.5 Flash"""
    
    def __init__(self):
        api_key = os.getenv("GOOGLE_AI_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_AI_API_KEY environment variable is required")
        
        genai.configure(api_key=api_key)
        
        # Try to use the most appropriate model
        # Common model names: gemini-pro, gemini-1.5-pro, gemini-1.5-flash
        # Fallback to gemini-pro if others fail
        model_name = 'models/gemini-2.5-flash-lite'
        # model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-pro")
        self.model = genai.GenerativeModel(model_name)
        # for m in genai.list_models():
        #     if 'generateContent' in m.supported_generation_methods:
        #         print(m.name)

        # System prompt for structured JSON output
        self.system_prompt = """You are an AI executive assistant that parses user commands and returns structured JSON.

Your task is to analyze the user's message and determine:
1. The action type: "schedule", "email", "remind", or "unknown"
2. Extract relevant entities (dates, times, emails, subjects, etc.)

Return ONLY valid JSON in this exact format:
{
    "action": "schedule|email|remind|unknown",
    "entities": {
        "subject": "Meeting title or email subject",
        "start_time": "ISO 8601 datetime string (e.g., 2024-01-15T14:00:00)",
        "end_time": "ISO 8601 datetime string (if applicable)",
        "recipient_email": "email@example.com (for email actions)",
        "body": "Email body content (for email actions)",
        "description": "Additional description or notes",
        "attendees": ["email1@example.com", "email2@example.com"],
        "reminder_time": "ISO 8601 datetime string (for remind actions)",
        "is_html": false
    },
    "confidence": 0.0-1.0
}

Rules:
- For scheduling: Extract date, time, duration, attendees, and subject
- For emails: Extract recipient email, subject, and body content
- For reminders: Extract reminder time and subject
- Use relative dates intelligently (e.g., "next Tuesday" -> actual date based on current date)
- Always use future dates, never past dates
- If action is unclear, set action to "unknown"
- Always return valid JSON, no additional text
"""
    
    async def parse_user_intent(self, user_message: str) -> Dict[str, Any]:
        """
        Parse user's natural language command into structured intent
        
        Args:
            user_message: User's natural language command
            
        Returns:
            Dictionary with action type and extracted entities
        """
        try:
            # Get current date and time for context
            now = datetime.now()
            current_date = now.strftime("%Y-%m-%d")
            current_time = now.strftime("%H:%M:%S")
            current_datetime = now.strftime("%Y-%m-%d %H:%M:%S")
            current_day = now.strftime("%A")  # Day of week name
            
            # Construct the prompt with current date context
            date_context = f"""
IMPORTANT: Today's date is {current_date} ({current_day}), current time is {current_time}.
When interpreting relative dates like "next Tuesday", "tomorrow", "next week", calculate the actual date based on today's date.
For example, if today is Monday and user says "next Tuesday", that means the Tuesday of next week.
Always use dates in the future, never in the past.
"""
            
            full_prompt = f"{self.system_prompt}\n{date_context}\n\nUser message: {user_message}\n\nJSON Response:"
            
            # Call Gemini API
            response = self.model.generate_content(full_prompt)
            
            # Extract JSON from response
            response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            elif response_text.startswith("```"):
                response_text = response_text[3:]
            
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            
            # Parse JSON
            parsed_intent = json.loads(response_text)
            
            # Validate and normalize the response
            return self._normalize_intent(parsed_intent)
            
        except json.JSONDecodeError as e:
            # Fallback: try to extract JSON from response
            print(f"JSON decode error: {e}")
            print(f"Response text: {response_text}")
            return {
                "action": ActionType.UNKNOWN,
                "entities": {},
                "confidence": 0.0
            }
        except Exception as e:
            print(f"Error parsing user intent: {e}")
            return {
                "action": ActionType.UNKNOWN,
                "entities": {},
                "confidence": 0.0
            }
    
    def _normalize_intent(self, intent: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize and validate the parsed intent"""
        action = intent.get("action", "unknown").lower()
        
        # Map to ActionType enum
        if action not in [a.value for a in ActionType]:
            action = ActionType.UNKNOWN.value
        
        entities = intent.get("entities", {})
        now = datetime.now()
        
        # Normalize datetime strings and validate they're in the future
        for time_key in ["start_time", "end_time", "reminder_time"]:
            if time_key in entities and entities[time_key]:
                try:
                    # Parse and re-format to ensure ISO 8601
                    dt = date_parser.parse(entities[time_key])
                    
                    # Check if date is in the past (more than 1 hour ago to account for timezone issues)
                    if dt < now:
                        # If date is in the past, it might be a year issue (e.g., 2024 vs 2025)
                        # Try adding a year and see if that makes more sense
                        dt_next_year = dt.replace(year=dt.year + 1)
                        if dt_next_year > now:
                            print(f"Warning: Date {dt} is in the past. Adjusting to {dt_next_year}")
                            dt = dt_next_year
                        else:
                            # If still in past or way off, add a year
                            from dateutil.relativedelta import relativedelta
                            dt = dt + relativedelta(years=1)
                            print(f"Warning: Date {entities[time_key]} was in the past. Adjusted to {dt}")
                    
                    entities[time_key] = dt.isoformat()
                except (ValueError, TypeError) as e:
                    # If parsing fails, remove invalid datetime
                    print(f"Warning: Could not parse datetime '{entities[time_key]}': {e}")
                    entities.pop(time_key, None)
        
        return {
            "action": action,
            "entities": entities,
            "confidence": intent.get("confidence", 0.5)
        }
