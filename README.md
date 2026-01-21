# AI Executive Assistant Automation

A full-stack AI-powered executive assistant that automates scheduling, follow-ups, and reminders using natural language processing.

## 🚀 Features

- **Natural Language Processing**: Send commands in plain English (e.g., "Schedule a meeting with Sarah next Tuesday")
- **Google Calendar Integration**: Automatically create and manage calendar events
- **Email Automation**: Send professional follow-up emails via SendGrid
- **Proactive Automation**: Daily digest emails with upcoming tasks
- **Modern Dashboard**: Clean, responsive UI to view events and email activity

## 🛠️ Tech Stack

- **Frontend**: Next.js 14 (React) with TypeScript and Tailwind CSS
- **Backend**: Python FastAPI
- **AI Engine**: Google Gemini 1.5 Flash
- **Integrations**: Google Calendar API, SendGrid API
- **Infrastructure**: GCP Always Free Tier (Cloud Run, Cloud Scheduler)

## 📁 Project Structure

```
executive-assistant-automation/
├── client/                 # Next.js frontend
│   ├── app/               # Next.js app directory
│   ├── components/        # React components
│   ├── lib/              # API client utilities
│   └── package.json
├── server/               # FastAPI backend
│   ├── app/              # Application modules
│   │   ├── ai_orchestrator.py    # Gemini AI integration
│   │   ├── calendar_service.py   # Google Calendar API
│   │   ├── email_service.py      # SendGrid integration
│   │   └── models.py             # Pydantic models
│   ├── main.py           # FastAPI application
│   └── requirements.txt
└── README.md
```

## 🔧 Setup Instructions

### Prerequisites

- Python 3.9+
- Node.js 18+
- Google Cloud account (for Calendar API)
- Google AI Studio account (for Gemini API)
- SendGrid account

### Backend Setup

1. **Navigate to server directory:**
   ```bash
   cd server
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   Create a `.env` file in the `server` directory:
   ```env
   GOOGLE_AI_API_KEY=your_gemini_api_key_here
   GOOGLE_CALENDAR_CREDENTIALS_FILE=credentials.json
   GOOGLE_CALENDAR_TOKEN_FILE=token.json
   GOOGLE_CALENDAR_ID=primary
   SENDGRID_API_KEY=your_sendgrid_api_key_here
   FROM_EMAIL=assistant@yourdomain.com
   API_HOST=0.0.0.0
   API_PORT=8000
   CORS_ORIGINS=http://localhost:3000
   CRON_SECRET_KEY=your_secret_key_for_cron_endpoint
   ```

5. **Set up Google Calendar API:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing one
   - Enable Google Calendar API
   - Create OAuth 2.0 credentials (Desktop app)
   - Download credentials and save as `server/credentials.json`
   - On first run, the app will open a browser for OAuth authorization

6. **Run the backend:**
   ```bash
   python main.py
   ```
   The API will be available at `http://localhost:8000`

### Frontend Setup

1. **Navigate to client directory:**
   ```bash
   cd client
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Set up environment variables:**
   Create a `.env.local` file in the `client` directory:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

4. **Run the development server:**
   ```bash
   npm run dev
   ```
   The app will be available at `http://localhost:3000`

## 📝 API Endpoints

### `POST /api/chat`
Process natural language commands and execute actions.

**Request:**
```json
{
  "message": "Schedule a meeting with Sarah next Tuesday at 2pm"
}
```

**Response:**
```json
{
  "success": true,
  "action": "schedule",
  "message": "Meeting scheduled: Meeting with Sarah",
  "data": {
    "event_id": "abc123",
    "event": {...}
  }
}
```

### `GET /api/calendar/events`
Get calendar events with optional date filters.

### `GET /api/calendar/availability`
Check if a time slot is available.

### `GET /api/emails/log`
Get email sending log.

### `POST /api/cron/daily-digest`
Proactive automation endpoint for Cloud Scheduler (requires `X-Cron-Secret` header).

## 🚀 Deployment to GCP

### Backend (Cloud Run)

1. **Create Dockerfile** (in `server/` directory):
   ```dockerfile
   FROM python:3.11-slim
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   COPY . .
   CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
   ```

2. **Deploy to Cloud Run:**
   ```bash
   gcloud run deploy ai-assistant-api \
     --source . \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated
   ```

### Frontend (Cloud Run or Vercel)

1. **Build the Next.js app:**
   ```bash
   npm run build
   ```

2. **Deploy to Vercel** (recommended for Next.js):
   ```bash
   npm install -g vercel
   vercel
   ```

   Or deploy to Cloud Run with a Dockerfile.

### Cloud Scheduler Setup

The daily digest endpoint is already implemented at `/api/cron/daily-digest`. To set it up with GCP Cloud Scheduler:

1. **Deploy your backend to Cloud Run** (see Backend deployment above)

2. **Enable Cloud Scheduler API:**
   ```bash
   gcloud services enable cloudscheduler.googleapis.com
   ```

3. **Create a scheduled job:**
   ```bash
   gcloud scheduler jobs create http daily-digest \
     --schedule="0 8 * * *" \
     --uri="https://your-cloud-run-url/api/cron/daily-digest" \
     --http-method=POST \
     --headers="X-Cron-Secret=your_secret_key_from_env" \
     --time-zone="America/New_York" \
     --location=us-central1
   ```

4. **Test the job:**
   ```bash
   gcloud scheduler jobs run daily-digest --location=us-central1
   ```

**For detailed setup instructions, see [CLOUD_SCHEDULER_SETUP.md](CLOUD_SCHEDULER_SETUP.md)**

**Note**: GCP Always Free Tier allows up to 3 Cloud Scheduler jobs per month.

## 🔒 Security Notes

- Never commit `.env` files or `credentials.json` to version control
- Use environment variables for all sensitive keys
- The `/api/cron/daily-digest` endpoint requires a secret header for security
- All API keys should be stored securely in GCP Secret Manager for production

## 📚 Usage Examples

### Scheduling a Meeting
```
"Schedule a meeting with john@example.com next Tuesday at 2pm for 1 hour"
```

### Sending an Email
```
"Send a follow-up email to sarah@example.com about the project update"
```

### Setting a Reminder
```
"Remind me to review the proposal tomorrow at 10am"
```

## 🤝 Contributing

This is a production-ready scaffold for a startup assignment. The code is modular and follows best practices for maintainability and scalability.

## 📄 License

This project is created for educational/assignment purposes.
