# Retell AI Webhook Server + Dashboard for Go Eco Climate Control

A production-ready Python Flask application that receives Retell AI call webhooks, stores call data, sends notifications, and provides a web dashboard for Go Eco Climate Control's HVAC services.

## Features

- **Webhook Receiver**: Receives call completion data from Retell AI
- **SQLite Database**: Stores all call data for history and analysis
- **Email Notifications**: Sends detailed call reports via Resend for every call
- **SMS Escalation Alerts**: Sends urgent SMS via Twilio for negative sentiment or escalations
- **Web Dashboard**: View call history, statistics, and full transcripts
- **Call Log Table**: Filterable, sortable table matching Retell's format
- **Export Options**: CSV download and Google Sheets export

## Project Structure

```
retell-webhook-server/
├── app.py                      # Main Flask application
├── config.py                   # Configuration and environment variables
├── models/
│   ├── __init__.py
│   └── call_log.py             # SQLAlchemy model for call logs
├── services/
│   ├── __init__.py
│   ├── email_service.py        # Resend email handling
│   ├── sms_service.py          # Twilio SMS handling
│   ├── sheets_service.py       # Google Sheets export
│   └── formatter.py            # Format call data for notifications
├── routes/
│   ├── __init__.py
│   ├── webhook.py              # Webhook endpoints
│   └── dashboard.py            # Dashboard routes
├── templates/
│   ├── base.html               # Base template with navigation
│   ├── dashboard.html          # Overview with statistics
│   ├── call_log.html           # Call log table view
│   └── call_detail.html        # Individual call detail view
├── static/
│   ├── css/style.css           # Custom styles
│   └── js/app.js               # Frontend JavaScript
├── utils/
│   ├── __init__.py
│   ├── logger.py               # Logging configuration
│   └── validators.py           # Payload validation
├── requirements.txt
├── .replit
├── replit.nix
├── .env.example
├── .gitignore
└── README.md
```

## Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Redirect to dashboard |
| `/dashboard` | GET | Overview with statistics |
| `/calls` | GET | Call log table with filtering |
| `/calls/<call_id>` | GET | Individual call detail |
| `/webhook/retell` | POST | Main webhook receiver |
| `/health` | GET | Health check endpoint |
| `/api/calls` | GET | JSON API for call data |
| `/api/export/csv` | GET | Download calls as CSV |
| `/api/export/sheets` | POST | Export to Google Sheets |
| `/test/email` | POST | Test email configuration |
| `/test/sms` | POST | Test SMS configuration |

## Setup Instructions

### 1. Clone to Replit

1. Create a new Replit project (Python template)
2. Clone or import this repository
3. Replit will automatically detect the configuration

### 2. Configure Secrets

In Replit, go to **Secrets** (lock icon in sidebar) and add:

| Secret Name | Required | Description |
|-------------|----------|-------------|
| `SECRET_KEY` | Yes | Flask secret key for sessions |
| `RESEND_API_KEY` | Yes | Resend API key for emails |
| `TWILIO_ACCOUNT_SID` | Yes | Twilio Account SID |
| `TWILIO_AUTH_TOKEN` | Yes | Twilio Auth Token |
| `TWILIO_FROM_NUMBER` | Yes | Your Twilio phone number |
| `APP_URL` | Recommended | Your Replit app URL |
| `GOOGLE_SHEETS_CREDENTIALS` | Optional | Google service account JSON |

### 3. Get API Keys

**Resend (Email)**
1. Sign up at [resend.com](https://resend.com)
2. Go to API Keys and create a new key
3. Add a verified domain for sending

**Twilio (SMS)**
1. Sign up at [twilio.com](https://www.twilio.com)
2. Get Account SID and Auth Token from Console
3. Get or buy a phone number

**Google Sheets (Optional)**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project or select existing
3. Enable Google Sheets API and Google Drive API
4. Create a Service Account
5. Download JSON key and paste as `GOOGLE_SHEETS_CREDENTIALS`

### 4. Deploy

1. Click **Run** to start the server
2. Replit will provide a URL like `https://your-project.username.repl.co`
3. For production, click **Deploy** for a stable URL

### 5. Configure Retell AI

1. Go to your Retell AI dashboard
2. Navigate to agent settings
3. Set webhook URL to: `https://your-replit-url/webhook/retell`
4. Save and test with a call

## Notification Recipients

### Email Recipients (All Calls)
- Jarad@goecollc.com
- goeccoclimatecontrol@gmail.com
- jnsltiffany@gmail.com

### SMS Recipients (Escalations Only)
- Marshall: +18563132300
- Tiffany: +12407228261

To modify recipients, edit `config.py`.

## Escalation Triggers

SMS alerts are sent when ANY of these conditions are true:
- `caller_sentiment` = "negative" or "frustrated"
- `user_sentiment` = "Negative"
- `escalation_required` = true

## Dashboard Features

### Call Log Table
The call log displays all calls with columns matching Retell's format:
- Time, Duration, Channel Type, Cost
- Session ID, End Reason, Status
- User Sentiment, From, To, Direction
- Session Outcome, Latency
- Division, Action Items, Escalation Required
- Caller Sentiment, Agent ID, Agent Name

### Filtering
- Date range picker
- Division dropdown
- Sentiment filters (user and caller)
- Outcome filter
- Escalation filter
- Search by phone number or call ID

### Export
- **CSV Download**: Instant download of filtered calls
- **Google Sheets**: Creates new spreadsheet with formatted data

## Testing

### Health Check
```bash
curl https://your-app.replit.app/health
```

### Test Email
```bash
curl -X POST https://your-app.replit.app/test/email
```

### Test SMS
```bash
curl -X POST https://your-app.replit.app/test/sms
```

### Test Webhook
```bash
curl -X POST https://your-app.replit.app/webhook/retell \
  -H "Content-Type: application/json" \
  -d '{
    "event": "call_ended",
    "call": {
      "call_id": "call_test_12345",
      "agent_id": "agent_test",
      "from_number": "+14048842632",
      "to_number": "+16784002098",
      "direction": "inbound",
      "call_status": "ended",
      "start_timestamp": 1733999520000,
      "end_timestamp": 1733999713000,
      "duration_ms": 193000,
      "cost": 1.728,
      "transcript": "agent: Thank you for calling Go Eco.\nuser: I need help with my heating.",
      "disconnection_reason": "agent_hangup",
      "call_analysis": {
        "call_successful": true,
        "user_sentiment": "Neutral",
        "call_summary": "Customer called about heating issue.",
        "custom_analysis_data": {
          "division": "Georgia",
          "escalation_required": false,
          "caller_sentiment": "neutral",
          "action_items": "Schedule technician visit for heating repair."
        }
      },
      "latency": {
        "e2e_p50": 2561
      }
    }
  }'
```

### Test Escalation (triggers SMS)
```bash
curl -X POST https://your-app.replit.app/webhook/retell \
  -H "Content-Type: application/json" \
  -d '{
    "event": "call_ended",
    "call": {
      "call_id": "call_escalation_test",
      "agent_id": "agent_test",
      "from_number": "+14048842632",
      "to_number": "+16784002098",
      "direction": "inbound",
      "call_status": "ended",
      "start_timestamp": 1733999520000,
      "end_timestamp": 1733999580000,
      "duration_ms": 60000,
      "cost": 0.50,
      "transcript": "agent: Thank you for calling.\nuser: This is unacceptable!",
      "disconnection_reason": "user_hangup",
      "call_analysis": {
        "call_successful": false,
        "user_sentiment": "Negative",
        "call_summary": "Frustrated customer needs immediate attention.",
        "custom_analysis_data": {
          "division": "Georgia",
          "escalation_required": true,
          "caller_sentiment": "frustrated",
          "action_items": "URGENT: Customer extremely upset. Manager callback required."
        }
      },
      "latency": {
        "e2e_p50": 3000
      }
    }
  }'
```

## Troubleshooting

### Database Issues
- Database is created automatically on first run
- Located at `calls.db` in project root
- Delete `calls.db` to reset (lose all data)

### Emails Not Sending
1. Check `RESEND_API_KEY` is correct
2. Verify your Resend domain is configured
3. Check Replit logs for errors
4. Test with `/test/email` endpoint

### SMS Not Sending
1. Verify all Twilio credentials
2. Check `TWILIO_FROM_NUMBER` format (+1XXXXXXXXXX)
3. Verify recipient numbers are valid
4. Check Twilio console for message logs

### Webhook Not Receiving
1. Verify Retell webhook URL is correct
2. Check Retell dashboard for delivery status
3. Ensure server is deployed and accessible
4. Check `/health` endpoint

### Google Sheets Export Failing
1. Verify service account JSON is valid
2. Ensure Sheets API and Drive API are enabled
3. Check service account has correct permissions

## Development

To run locally:

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Copy and edit environment file
cp .env.example .env
# Edit .env with your credentials

# Run server
python app.py
```

## Database Schema

The `call_logs` table stores:
- Call identification (call_id, agent_id)
- Phone numbers (from_number, to_number)
- Timing (start_timestamp, end_timestamp, duration)
- Status (call_status, end_reason, session_outcome)
- Cost and performance metrics
- Analysis (call_successful, user_sentiment, call_summary)
- Custom analysis (division, escalation_required, caller_sentiment, action_items)
- Full transcript
- Notification status (email_sent, sms_sent)

## License

Proprietary - Go Eco Climate Control
