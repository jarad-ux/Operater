"""
CallLog model for storing Retell AI call data.
"""

from datetime import datetime
from models import db
import json


class CallLog(db.Model):
    """Model for storing call log data from Retell AI webhooks."""

    __tablename__ = 'call_logs'

    id = db.Column(db.Integer, primary_key=True)
    call_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    agent_id = db.Column(db.String(100))
    agent_name = db.Column(db.String(100), default='ARmini-v40')

    # Call details
    from_number = db.Column(db.String(20))
    to_number = db.Column(db.String(20))
    direction = db.Column(db.String(20))  # inbound/outbound
    channel_type = db.Column(db.String(20), default='phone_call')

    # Timing
    start_timestamp = db.Column(db.DateTime)
    end_timestamp = db.Column(db.DateTime)
    duration_ms = db.Column(db.Integer, default=0)
    duration_formatted = db.Column(db.String(20))  # "3:14" format

    # Status
    call_status = db.Column(db.String(50))  # ended, error
    end_reason = db.Column(db.String(50))  # user_hangup, agent_hangup, call_transfer, error
    session_outcome = db.Column(db.String(50))  # Successful, Unsuccessful

    # Cost & Performance
    cost = db.Column(db.Float, default=0.0)
    latency_e2e = db.Column(db.Integer)  # milliseconds

    # Analysis
    call_successful = db.Column(db.Boolean, default=False)
    user_sentiment = db.Column(db.String(50), default='Unknown')  # Positive, Neutral, Negative, Unknown
    call_summary = db.Column(db.Text)

    # Custom Analysis
    division = db.Column(db.String(50), default='unknown', index=True)  # Nevada, Maryland, Georgia, unknown
    escalation_required = db.Column(db.Boolean, default=False, index=True)
    caller_sentiment = db.Column(db.String(50), default='unknown')  # positive, neutral, negative, frustrated
    action_items = db.Column(db.Text)

    # Content
    transcript = db.Column(db.Text)
    transcript_json = db.Column(db.Text)  # JSON string of transcript_object

    # Metadata
    raw_payload = db.Column(db.Text)  # Store full JSON for debugging
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    # Notification tracking
    email_sent = db.Column(db.Boolean, default=False)
    sms_sent = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<CallLog {self.call_id[:20]}...>'

    @property
    def call_id_short(self):
        """Return truncated call ID for display."""
        if self.call_id and len(self.call_id) > 15:
            return f"{self.call_id[:12]}..."
        return self.call_id

    @property
    def agent_id_short(self):
        """Return truncated agent ID for display."""
        if self.agent_id and len(self.agent_id) > 15:
            return f"{self.agent_id[:12]}..."
        return self.agent_id

    @property
    def action_items_short(self):
        """Return truncated action items for table display."""
        if self.action_items and len(self.action_items) > 40:
            return f"{self.action_items[:37]}..."
        return self.action_items or ''

    @property
    def cost_formatted(self):
        """Return formatted cost string."""
        return f"${self.cost:.3f}" if self.cost else "$0.000"

    @property
    def latency_formatted(self):
        """Return formatted latency string."""
        return f"{self.latency_e2e}ms" if self.latency_e2e else ""

    @property
    def end_reason_display(self):
        """Return human-readable end reason."""
        if not self.end_reason:
            return ""
        return self.end_reason.replace("_", " ")

    @property
    def transcript_objects(self):
        """Parse and return transcript JSON as list."""
        if self.transcript_json:
            try:
                return json.loads(self.transcript_json)
            except json.JSONDecodeError:
                pass
        return []

    def to_dict(self):
        """Convert model to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'call_id': self.call_id,
            'call_id_short': self.call_id_short,
            'agent_id': self.agent_id,
            'agent_id_short': self.agent_id_short,
            'agent_name': self.agent_name,
            'from_number': self.from_number,
            'to_number': self.to_number,
            'direction': self.direction,
            'channel_type': self.channel_type,
            'start_timestamp': self.start_timestamp.isoformat() if self.start_timestamp else None,
            'end_timestamp': self.end_timestamp.isoformat() if self.end_timestamp else None,
            'duration_ms': self.duration_ms,
            'duration_formatted': self.duration_formatted,
            'call_status': self.call_status,
            'end_reason': self.end_reason,
            'end_reason_display': self.end_reason_display,
            'session_outcome': self.session_outcome,
            'cost': self.cost,
            'cost_formatted': self.cost_formatted,
            'latency_e2e': self.latency_e2e,
            'latency_formatted': self.latency_formatted,
            'call_successful': self.call_successful,
            'user_sentiment': self.user_sentiment,
            'call_summary': self.call_summary,
            'division': self.division,
            'escalation_required': self.escalation_required,
            'caller_sentiment': self.caller_sentiment,
            'action_items': self.action_items,
            'action_items_short': self.action_items_short,
            'transcript': self.transcript,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'email_sent': self.email_sent,
            'sms_sent': self.sms_sent
        }

    def to_csv_row(self):
        """Return list of values for CSV export."""
        return [
            self.created_at.strftime('%Y-%m-%d %H:%M:%S PST') if self.created_at else '',
            self.duration_formatted or '0:00',
            self.channel_type or 'phone_call',
            self.cost_formatted,
            self.call_id,
            self.end_reason_display,
            self.call_status or '',
            self.user_sentiment or 'Unknown',
            self.from_number or '',
            self.to_number or '',
            self.direction or '',
            self.session_outcome or '',
            self.latency_formatted,
            self.division or '',
            self.action_items or '',
            str(self.escalation_required).lower() if self.escalation_required is not None else '',
            self.caller_sentiment or '',
            self.agent_id or '',
            self.agent_name or ''
        ]

    @staticmethod
    def csv_headers():
        """Return CSV column headers."""
        return [
            'Time',
            'Duration',
            'Channel Type',
            'Cost',
            'Session ID',
            'End Reason',
            'Session Status',
            'User Sentiment',
            'From',
            'To',
            'Direction',
            'Session Outcome',
            'End to End Latency',
            'division',
            'action_items',
            'escalation_required',
            'caller_sentiment',
            'Agent ID',
            'Agent Name'
        ]

    @classmethod
    def from_webhook_payload(cls, payload: dict) -> 'CallLog':
        """
        Create a CallLog instance from a Retell webhook payload.

        Args:
            payload: The webhook payload dictionary

        Returns:
            CallLog instance (not yet committed to database)
        """
        import pytz
        from datetime import datetime as dt

        call_data = payload.get('call', {})
        call_analysis = call_data.get('call_analysis', {})
        custom_analysis = call_analysis.get('custom_analysis_data', {})
        latency = call_data.get('latency', {})

        # Parse timestamps
        start_ts = call_data.get('start_timestamp')
        end_ts = call_data.get('end_timestamp')

        start_dt = None
        end_dt = None
        if start_ts:
            start_dt = dt.fromtimestamp(start_ts / 1000, tz=pytz.UTC)
        if end_ts:
            end_dt = dt.fromtimestamp(end_ts / 1000, tz=pytz.UTC)

        # Calculate duration
        duration_ms = call_data.get('duration_ms', 0)
        total_seconds = duration_ms // 1000
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        duration_formatted = f"{minutes}:{seconds:02d}"

        # Determine session outcome
        call_successful = call_analysis.get('call_successful', False)
        session_outcome = 'Successful' if call_successful else 'Unsuccessful'

        # Parse escalation_required (could be string or bool)
        escalation = custom_analysis.get('escalation_required', False)
        if isinstance(escalation, str):
            escalation = escalation.lower() == 'true'

        # Serialize transcript object
        transcript_obj = call_data.get('transcript_object', [])
        transcript_json = json.dumps(transcript_obj) if transcript_obj else None

        return cls(
            call_id=call_data.get('call_id', ''),
            agent_id=call_data.get('agent_id', ''),
            agent_name='ARmini-v40',  # Default agent name
            from_number=call_data.get('from_number', ''),
            to_number=call_data.get('to_number', ''),
            direction=call_data.get('direction', ''),
            channel_type='phone_call',
            start_timestamp=start_dt,
            end_timestamp=end_dt,
            duration_ms=duration_ms,
            duration_formatted=duration_formatted,
            call_status=call_data.get('call_status', ''),
            end_reason=call_data.get('disconnection_reason', ''),
            session_outcome=session_outcome,
            cost=call_data.get('cost', 0.0),
            latency_e2e=latency.get('e2e_p50'),
            call_successful=call_successful,
            user_sentiment=call_analysis.get('user_sentiment', 'Unknown'),
            call_summary=call_analysis.get('call_summary', ''),
            division=custom_analysis.get('division', 'unknown'),
            escalation_required=escalation,
            caller_sentiment=custom_analysis.get('caller_sentiment', 'unknown'),
            action_items=custom_analysis.get('action_items', ''),
            transcript=call_data.get('transcript', ''),
            transcript_json=transcript_json,
            raw_payload=json.dumps(payload)
        )
