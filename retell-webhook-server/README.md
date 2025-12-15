# Retell AI Webhook Server for Go Eco Climate Control

A production-ready Python Flask webhook server that receives Retell AI call completion webhooks and handles notifications for Go Eco Climate Control's HVAC services across Nevada, Maryland, and Georgia.

## Features

- **Email Notifications**: Sends detailed call reports for every completed call via Resend
- **SMS Escalation Alerts**: Sends urgent SMS via Twilio when calls have negative sentiment or require escalation
- **Professional Formatting**: Beautiful HTML emails with full call transcripts
- **Background Processing**: Non-blocking webhook responses for optimal performance
- **Comprehensive Logging**: Detailed logs with sensitive data masking

## Project Structure

```
retell-webhook-server/
├── app.py                 # Main Flask application
├── config.py              # Configuration and environment variables
├── services/
│   ├── __init__.py
│   ├── email_service.py   # Resend email handling
│   ├── sms_service.py     # Twilio SMS handling
│   └── formatter.py       # Format call data for email/SMS
├── utils/
│   ├── __init__.py
│   ├── logger.py          # Logging configuration
│   └── validators.py      # Webhook payload validation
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
| `/` | GET | Landing page with server status |
| `/health` | GET | Health check for monitoring |
| `/webhook/retell` | POST | Main webhook receiver for Retell AI |
| `/test/email` | POST | Test email configuration |
| `/test/sms` | POST | Test SMS configuration |

## Setup Instructions

### 1. Clone to Replit

1. Create a new Replit project (Python template)
2. Clone or import this repository
3. Replit will automatically detect the configuration

### 2. Configure Secrets

In Replit, go to **Secrets** (lock icon in sidebar) and add:

| Secret Name | Description | Where to Get |
|-------------|-------------|--------------|
| `RESEND_API_KEY` | Resend API key for emails | [resend.com/api-keys](https://resend.com/api-keys) |
| `TWILIO_ACCOUNT_SID` | Twilio Account SID | [console.twilio.com](https://console.twilio.com) |
| `TWILIO_AUTH_TOKEN` | Twilio Auth Token | Twilio Console |
| `TWILIO_FROM_NUMBER` | Your Twilio phone number | Twilio Console (format: +1XXXXXXXXXX) |

Optional:
| `RESEND_FROM_EMAIL` | Custom from email address | Must be verified in Resend |
| `LOG_LEVEL` | Logging level (DEBUG/INFO/WARNING/ERROR) | Default: INFO |

### 3. Deploy

1. Click **Run** to start the server
2. Replit will provide a URL like `https://your-project.username.repl.co`
3. For production, click **Deploy** to get a stable deployment URL

### 4. Configure Retell AI

1. Go to your Retell AI dashboard
2. Navigate to your agent settings
3. Set the webhook URL to: `https://your-replit-url/webhook/retell`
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

## Testing

### Test with curl

```bash
# Health check
curl https://your-app.replit.app/health

# Test email (POST)
curl -X POST https://your-app.replit.app/test/email

# Test SMS (POST)
curl -X POST https://your-app.replit.app/test/sms

# Test webhook with sample payload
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

### Test Escalation SMS

To trigger an SMS alert, use this payload with negative sentiment:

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
      "end_timestamp": 1733999713000,
      "duration_ms": 60000,
      "cost": 0.50,
      "transcript": "agent: Thank you for calling.\nuser: This is unacceptable!",
      "disconnection_reason": "user_hangup",
      "call_analysis": {
        "call_successful": false,
        "user_sentiment": "Negative",
        "call_summary": "Frustrated customer, needs immediate attention.",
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

### Emails not sending
1. Check `RESEND_API_KEY` is set correctly
2. Verify your Resend domain is configured
3. Check Replit logs for error messages
4. Test with `/test/email` endpoint

### SMS not sending
1. Verify all Twilio credentials are correct
2. Check `TWILIO_FROM_NUMBER` format (+1XXXXXXXXXX)
3. Verify recipient numbers are valid
4. Check Twilio console for message logs
5. Test with `/test/sms` endpoint

### Webhook not receiving data
1. Verify Retell webhook URL is correct
2. Check Retell dashboard for webhook delivery status
3. Ensure server is deployed and accessible
4. Check Replit logs for incoming requests

### Server errors
1. Check Replit logs for stack traces
2. Verify all environment variables are set
3. Test health endpoint: `/health`

## Email Preview

Emails include:
- Call details (ID, duration, cost, phone numbers)
- Analysis results (sentiment, success status)
- Division and escalation status
- Action items highlighted
- Full transcript with timestamps

## SMS Format

```
GO ECO ESCALATION

Division: Georgia
Caller: +14048842632
Sentiment: FRUSTRATED
Escalation: YES

Issue: Customer heating not working, needs urgent...

Call ID: call_4238f...
```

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

## License

Proprietary - Go Eco Climate Control
