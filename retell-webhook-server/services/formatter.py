"""
Call data formatter for Retell webhook payloads.
Transforms raw webhook data into formatted email and SMS content.
"""

from datetime import datetime
from typing import Dict, Any, Optional, List
import pytz


class CallDataFormatter:
    """Formats Retell call data for email and SMS notifications."""

    TIMEZONE = pytz.timezone("US/Pacific")

    def __init__(self, payload: dict):
        """
        Initialize formatter with webhook payload.

        Args:
            payload: Raw webhook payload from Retell
        """
        self.payload = payload
        self.call_data = payload.get("call", {})
        self.call_analysis = self.call_data.get("call_analysis", {})
        self.custom_analysis = self.call_analysis.get("custom_analysis_data", {})
        self.latency = self.call_data.get("latency", {})

    def get_call_id(self) -> str:
        """Get the call ID."""
        return self.call_data.get("call_id", "unknown")

    def get_call_id_short(self) -> str:
        """Get truncated call ID for display."""
        call_id = self.get_call_id()
        if len(call_id) > 25:
            return f"{call_id[:20]}...{call_id[-4:]}"
        return call_id

    def get_agent_id(self) -> str:
        """Get the agent ID."""
        return self.call_data.get("agent_id", "unknown")

    def get_from_number(self) -> str:
        """Get the caller's phone number."""
        return self.call_data.get("from_number", "unknown")

    def get_to_number(self) -> str:
        """Get the destination phone number."""
        return self.call_data.get("to_number", "unknown")

    def get_direction(self) -> str:
        """Get call direction (inbound/outbound)."""
        return self.call_data.get("direction", "unknown").capitalize()

    def get_call_status(self) -> str:
        """Get the call status."""
        return self.call_data.get("call_status", "unknown").capitalize()

    def get_disconnection_reason(self) -> str:
        """Get the disconnection reason."""
        reason = self.call_data.get("disconnection_reason", "unknown")
        return reason.replace("_", " ").capitalize()

    def get_cost(self) -> str:
        """Get formatted call cost."""
        cost = self.call_data.get("cost", 0)
        return f"${cost:.2f}"

    def get_duration_formatted(self) -> str:
        """Get duration in human-readable format."""
        duration_ms = self.call_data.get("duration_ms", 0)
        total_seconds = duration_ms // 1000
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes} min {seconds} sec"

    def get_latency(self) -> str:
        """Get end-to-end latency."""
        latency = self.latency.get("e2e_p50", 0)
        return f"{latency}ms"

    def _timestamp_to_datetime(self, timestamp_ms: int) -> datetime:
        """Convert millisecond timestamp to datetime in PST."""
        if not timestamp_ms:
            return None
        dt = datetime.fromtimestamp(timestamp_ms / 1000, tz=pytz.UTC)
        return dt.astimezone(self.TIMEZONE)

    def get_start_time(self) -> Optional[datetime]:
        """Get call start time as datetime."""
        return self._timestamp_to_datetime(self.call_data.get("start_timestamp"))

    def get_end_time(self) -> Optional[datetime]:
        """Get call end time as datetime."""
        return self._timestamp_to_datetime(self.call_data.get("end_timestamp"))

    def get_start_time_formatted(self) -> str:
        """Get formatted start time."""
        dt = self.get_start_time()
        if dt:
            return dt.strftime("%m/%d/%Y %H:%M PST")
        return "unknown"

    def get_end_time_formatted(self) -> str:
        """Get formatted end time."""
        dt = self.get_end_time()
        if dt:
            return dt.strftime("%m/%d/%Y %H:%M PST")
        return "unknown"

    def get_time_range_formatted(self) -> str:
        """Get formatted time range."""
        start = self.get_start_time()
        end = self.get_end_time()
        if start and end:
            return f"{start.strftime('%m/%d/%Y %H:%M')} - {end.strftime('%H:%M')} PST"
        return "unknown"

    # Analysis fields
    def get_call_successful(self) -> bool:
        """Check if call was successful."""
        return self.call_analysis.get("call_successful", False)

    def get_call_successful_display(self) -> str:
        """Get display string for call success."""
        return "Yes" if self.get_call_successful() else "No"

    def get_user_sentiment(self) -> str:
        """Get user sentiment from analysis."""
        return self.call_analysis.get("user_sentiment", "unknown")

    def get_call_summary(self) -> str:
        """Get AI-generated call summary."""
        return self.call_analysis.get("call_summary", "No summary available")

    # Custom analysis fields
    def get_division(self) -> str:
        """Get the division/location."""
        return self.custom_analysis.get("division", "Unknown")

    def get_escalation_required(self) -> bool:
        """Check if escalation is required."""
        value = self.custom_analysis.get("escalation_required", False)
        if isinstance(value, str):
            return value.lower() == "true"
        return bool(value)

    def get_escalation_display(self) -> str:
        """Get display string for escalation status."""
        return "Yes" if self.get_escalation_required() else "No"

    def get_caller_sentiment(self) -> str:
        """Get caller sentiment from custom analysis."""
        return self.custom_analysis.get("caller_sentiment", "unknown")

    def get_action_items(self) -> str:
        """Get action items from analysis."""
        return self.custom_analysis.get("action_items", "No action items")

    def needs_escalation_sms(self) -> bool:
        """
        Determine if this call should trigger an escalation SMS.

        Returns True if:
        - caller_sentiment is "negative" or "frustrated"
        - OR escalation_required is true
        - OR user_sentiment is "Negative"
        """
        caller_sentiment = self.get_caller_sentiment().lower()
        user_sentiment = self.get_user_sentiment().lower()
        escalation_required = self.get_escalation_required()

        return (
            caller_sentiment in ["negative", "frustrated"] or
            user_sentiment == "negative" or
            escalation_required
        )

    def get_transcript_formatted(self) -> str:
        """
        Get formatted transcript with speaker labels and timestamps.

        Uses transcript_object if available, falls back to plain transcript.
        """
        # Try transcript_object first (has timestamps)
        transcript_obj = self.call_data.get("transcript_object", [])
        if transcript_obj:
            return self._format_transcript_object(transcript_obj)

        # Fall back to plain transcript
        transcript = self.call_data.get("transcript", "")
        if transcript:
            return self._format_plain_transcript(transcript)

        return "No transcript available"

    def _format_transcript_object(self, transcript_obj: List[Dict]) -> str:
        """Format transcript from transcript_object with timestamps."""
        lines = []
        start_time = self.get_start_time()

        for entry in transcript_obj:
            role = entry.get("role", "unknown").upper()
            content = entry.get("content", "")
            timestamp_ms = entry.get("timestamp", 0)

            # Calculate actual time if we have start time
            if start_time:
                actual_time = start_time.timestamp() + (timestamp_ms / 1000)
                time_dt = datetime.fromtimestamp(actual_time, tz=self.TIMEZONE)
                time_str = time_dt.strftime("%H:%M:%S")
                lines.append(f"[{time_str}] {role}: {content}")
            else:
                # Use relative timestamp
                seconds = timestamp_ms // 1000
                minutes = seconds // 60
                secs = seconds % 60
                lines.append(f"[{minutes:02d}:{secs:02d}] {role}: {content}")

        return "\n\n".join(lines)

    def _format_plain_transcript(self, transcript: str) -> str:
        """Format plain transcript string."""
        lines = transcript.split("\n")
        formatted = []

        for line in lines:
            line = line.strip()
            if line:
                # Capitalize speaker labels
                if line.lower().startswith("agent:"):
                    formatted.append(f"AGENT: {line[6:].strip()}")
                elif line.lower().startswith("user:"):
                    formatted.append(f"USER: {line[5:].strip()}")
                else:
                    formatted.append(line)

        return "\n\n".join(formatted)

    def generate_email_subject(self) -> str:
        """Generate email subject line."""
        division = self.get_division()
        direction = self.get_direction()
        from_number = self.get_from_number()
        sentiment = self.get_caller_sentiment().upper()

        return f"[{division}] {direction} Call - {from_number} - {sentiment}"

    def generate_plain_text_email(self, app_url: str = None) -> str:
        """Generate plain text email body."""
        from config import Config

        emoji_success = "Yes" if self.get_call_successful() else "No"
        emoji_escalation = "Yes" if self.get_escalation_required() else "No"

        # Generate dashboard links
        base_url = app_url or Config.APP_URL
        call_id = self.get_call_id()
        view_call_url = f"{base_url}/calls/{call_id}"
        automation_url = f"{base_url}/automations?call_id={call_id}"

        return f"""
================================================================================
                           GO ECO CALL REPORT
================================================================================

QUICK LINKS
--------------------------------------------------------------------------------
View Call Details: {view_call_url}
Run Automation:    {automation_url}

CALL DETAILS
--------------------------------------------------------------------------------
Call ID:        {self.get_call_id_short()}
Agent:          {self.get_agent_id()[:30]}
Direction:      {self.get_direction()}
Phone:          {self.get_from_number()} -> {self.get_to_number()}
Date/Time:      {self.get_time_range_formatted()}
Duration:       {self.get_duration_formatted()}
Cost:           {self.get_cost()}

ANALYSIS
--------------------------------------------------------------------------------
Call Successful:      {emoji_success}
Call Status:          {self.get_call_status()}
User Sentiment:       {self.get_user_sentiment()}
Disconnection:        {self.get_disconnection_reason()}
Latency (E2E):        {self.get_latency()}

CUSTOM ANALYSIS
--------------------------------------------------------------------------------
Division:             {self.get_division()}
Escalation Required:  {emoji_escalation}
Caller Sentiment:     {self.get_caller_sentiment()}

ACTION ITEMS
--------------------------------------------------------------------------------
{self.get_action_items()}

CALL SUMMARY
--------------------------------------------------------------------------------
{self.get_call_summary()}

FULL TRANSCRIPT
--------------------------------------------------------------------------------
{self.get_transcript_formatted()}

================================================================================
                          END OF CALL REPORT
================================================================================
"""

    def generate_html_email(self, app_url: str = None) -> str:
        """Generate HTML email body with professional styling."""
        from config import Config

        success_icon = "&#10004;" if self.get_call_successful() else "&#10008;"
        success_color = "#28a745" if self.get_call_successful() else "#dc3545"
        escalation_icon = "&#10004;" if self.get_escalation_required() else "&#10008;"
        escalation_color = "#dc3545" if self.get_escalation_required() else "#28a745"

        # Sentiment colors
        sentiment = self.get_caller_sentiment().lower()
        if sentiment in ["negative", "frustrated"]:
            sentiment_color = "#dc3545"
            sentiment_icon = "&#128544;"
        elif sentiment == "positive":
            sentiment_color = "#28a745"
            sentiment_icon = "&#128512;"
        else:
            sentiment_color = "#6c757d"
            sentiment_icon = "&#128528;"

        # Format transcript for HTML
        transcript_html = self.get_transcript_formatted().replace("\n\n", "<br><br>").replace("\n", "<br>")

        # Generate dashboard links
        base_url = app_url or Config.APP_URL
        call_id = self.get_call_id()
        view_call_url = f"{base_url}/calls/{call_id}"
        automation_url = f"{base_url}/automations?call_id={call_id}"

        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Go Eco Call Report</title>
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #f5f5f5;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f5f5f5; padding: 20px 0;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #2d5016 0%, #4a7c23 100%); padding: 30px; border-radius: 8px 8px 0 0; text-align: center;">
                            <h1 style="color: #ffffff; margin: 0; font-size: 24px; font-weight: 600;">
                                &#128222; GO ECO CALL REPORT
                            </h1>
                            <p style="color: #c8e6c9; margin: 10px 0 0 0; font-size: 14px;">
                                {self.get_division()} Division | {self.get_direction()} Call
                            </p>
                        </td>
                    </tr>

                    <!-- Quick Actions -->
                    <tr>
                        <td style="padding: 20px 25px; background-color: #f0f9f0; border-bottom: 1px solid #e0e0e0;">
                            <table width="100%" cellpadding="0" cellspacing="0">
                                <tr>
                                    <td style="text-align: center;">
                                        <a href="{view_call_url}" style="display: inline-block; background-color: #2d5016; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: 600; font-size: 14px; margin-right: 10px;">
                                            &#128065; View Call Details
                                        </a>
                                        <a href="{automation_url}" style="display: inline-block; background-color: #7c3aed; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: 600; font-size: 14px;">
                                            &#9889; Run Automation
                                        </a>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- Call Details -->
                    <tr>
                        <td style="padding: 25px;">
                            <h2 style="color: #333; font-size: 16px; margin: 0 0 15px 0; padding-bottom: 10px; border-bottom: 2px solid #e0e0e0;">
                                &#128222; CALL DETAILS
                            </h2>
                            <table width="100%" cellpadding="8" cellspacing="0" style="font-size: 14px;">
                                <tr>
                                    <td style="color: #666; width: 40%;">Call ID:</td>
                                    <td style="color: #333; font-family: monospace; font-size: 12px;">{self.get_call_id_short()}</td>
                                </tr>
                                <tr style="background-color: #f9f9f9;">
                                    <td style="color: #666;">Agent:</td>
                                    <td style="color: #333;">{self.get_agent_id()[:35]}</td>
                                </tr>
                                <tr>
                                    <td style="color: #666;">Direction:</td>
                                    <td style="color: #333;"><strong>{self.get_direction()}</strong></td>
                                </tr>
                                <tr style="background-color: #f9f9f9;">
                                    <td style="color: #666;">Phone:</td>
                                    <td style="color: #333;">{self.get_from_number()} &#8594; {self.get_to_number()}</td>
                                </tr>
                                <tr>
                                    <td style="color: #666;">Date/Time:</td>
                                    <td style="color: #333;">{self.get_time_range_formatted()}</td>
                                </tr>
                                <tr style="background-color: #f9f9f9;">
                                    <td style="color: #666;">Duration:</td>
                                    <td style="color: #333;">{self.get_duration_formatted()}</td>
                                </tr>
                                <tr>
                                    <td style="color: #666;">Cost:</td>
                                    <td style="color: #333; font-weight: 600;">{self.get_cost()}</td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- Analysis -->
                    <tr>
                        <td style="padding: 0 25px 25px 25px;">
                            <h2 style="color: #333; font-size: 16px; margin: 0 0 15px 0; padding-bottom: 10px; border-bottom: 2px solid #e0e0e0;">
                                &#128202; ANALYSIS
                            </h2>
                            <table width="100%" cellpadding="8" cellspacing="0" style="font-size: 14px;">
                                <tr>
                                    <td style="color: #666; width: 40%;">Call Successful:</td>
                                    <td style="color: {success_color}; font-weight: 600;">{success_icon} {self.get_call_successful_display()}</td>
                                </tr>
                                <tr style="background-color: #f9f9f9;">
                                    <td style="color: #666;">Call Status:</td>
                                    <td style="color: #333;">{self.get_call_status()}</td>
                                </tr>
                                <tr>
                                    <td style="color: #666;">User Sentiment:</td>
                                    <td style="color: #333;">{self.get_user_sentiment()}</td>
                                </tr>
                                <tr style="background-color: #f9f9f9;">
                                    <td style="color: #666;">Disconnection:</td>
                                    <td style="color: #333;">{self.get_disconnection_reason()}</td>
                                </tr>
                                <tr>
                                    <td style="color: #666;">Latency (E2E):</td>
                                    <td style="color: #333;">{self.get_latency()}</td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- Custom Analysis -->
                    <tr>
                        <td style="padding: 0 25px 25px 25px;">
                            <h2 style="color: #333; font-size: 16px; margin: 0 0 15px 0; padding-bottom: 10px; border-bottom: 2px solid #e0e0e0;">
                                &#127970; CUSTOM ANALYSIS
                            </h2>
                            <table width="100%" cellpadding="8" cellspacing="0" style="font-size: 14px;">
                                <tr>
                                    <td style="color: #666; width: 40%;">Division:</td>
                                    <td style="color: #333; font-weight: 600;">{self.get_division()}</td>
                                </tr>
                                <tr style="background-color: #f9f9f9;">
                                    <td style="color: #666;">Escalation Required:</td>
                                    <td style="color: {escalation_color}; font-weight: 600;">{escalation_icon} {self.get_escalation_display()}</td>
                                </tr>
                                <tr>
                                    <td style="color: #666;">Caller Sentiment:</td>
                                    <td style="color: {sentiment_color}; font-weight: 600;">{sentiment_icon} {self.get_caller_sentiment().capitalize()}</td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- Action Items -->
                    <tr>
                        <td style="padding: 0 25px 25px 25px;">
                            <h2 style="color: #333; font-size: 16px; margin: 0 0 15px 0; padding-bottom: 10px; border-bottom: 2px solid #e0e0e0;">
                                &#128203; ACTION ITEMS
                            </h2>
                            <div style="background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; font-size: 14px; color: #856404;">
                                {self.get_action_items()}
                            </div>
                        </td>
                    </tr>

                    <!-- Call Summary -->
                    <tr>
                        <td style="padding: 0 25px 25px 25px;">
                            <h2 style="color: #333; font-size: 16px; margin: 0 0 15px 0; padding-bottom: 10px; border-bottom: 2px solid #e0e0e0;">
                                &#128172; CALL SUMMARY
                            </h2>
                            <div style="background-color: #e7f3ff; border-left: 4px solid #2196f3; padding: 15px; font-size: 14px; color: #0d47a1;">
                                {self.get_call_summary()}
                            </div>
                        </td>
                    </tr>

                    <!-- Transcript -->
                    <tr>
                        <td style="padding: 0 25px 25px 25px;">
                            <h2 style="color: #333; font-size: 16px; margin: 0 0 15px 0; padding-bottom: 10px; border-bottom: 2px solid #e0e0e0;">
                                &#128221; FULL TRANSCRIPT
                            </h2>
                            <div style="background-color: #f8f9fa; border: 1px solid #dee2e6; border-radius: 4px; padding: 15px; font-size: 13px; color: #333; line-height: 1.6; max-height: 400px; overflow-y: auto;">
                                {transcript_html}
                            </div>
                        </td>
                    </tr>

                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8f9fa; padding: 20px; border-radius: 0 0 8px 8px; text-align: center; border-top: 1px solid #e0e0e0;">
                            <p style="color: #666; font-size: 12px; margin: 0;">
                                Go Eco Climate Control | Automated Call Report<br>
                                <span style="color: #999;">Call ID: {self.get_call_id()}</span>
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""

    def generate_sms_message(self, app_url: str = None) -> str:
        """Generate SMS message for escalation alert."""
        from config import Config

        action_items = self.get_action_items()
        # Truncate action items to fit SMS
        if len(action_items) > 80:
            action_items = action_items[:77] + "..."

        base_url = app_url or Config.APP_URL
        call_id = self.get_call_id()
        view_url = f"{base_url}/calls/{call_id}"

        return f"""GO ECO ESCALATION

Division: {self.get_division()}
Caller: {self.get_from_number()}
Sentiment: {self.get_caller_sentiment().upper()}
Escalation: {"YES" if self.get_escalation_required() else "NO"}

Issue: {action_items}

View: {view_url}"""

    def to_dict(self) -> Dict[str, Any]:
        """Convert parsed data to dictionary for easy access."""
        return {
            "call_id": self.get_call_id(),
            "call_id_short": self.get_call_id_short(),
            "agent_id": self.get_agent_id(),
            "from_number": self.get_from_number(),
            "to_number": self.get_to_number(),
            "direction": self.get_direction(),
            "call_status": self.get_call_status(),
            "disconnection_reason": self.get_disconnection_reason(),
            "cost": self.get_cost(),
            "duration": self.get_duration_formatted(),
            "time_range": self.get_time_range_formatted(),
            "latency": self.get_latency(),
            "call_successful": self.get_call_successful(),
            "user_sentiment": self.get_user_sentiment(),
            "call_summary": self.get_call_summary(),
            "custom_analysis": {
                "division": self.get_division(),
                "escalation_required": self.get_escalation_required(),
                "caller_sentiment": self.get_caller_sentiment(),
                "action_items": self.get_action_items()
            },
            "needs_escalation": self.needs_escalation_sms(),
            "transcript": self.get_transcript_formatted()
        }
