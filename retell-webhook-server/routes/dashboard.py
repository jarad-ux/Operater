"""
Dashboard routes for viewing call logs and statistics.
"""

import csv
import io
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, jsonify, Response, redirect, url_for

from models import db
from models.call_log import CallLog
from services.sheets_service import SheetsService
from utils.logger import get_logger
from config import Config

dashboard_bp = Blueprint('dashboard', __name__)
logger = get_logger('retell_webhook.routes.dashboard')

# Initialize services
sheets_service = SheetsService()


@dashboard_bp.route('/')
def index():
    """Redirect to dashboard."""
    return redirect(url_for('dashboard.dashboard_overview'))


@dashboard_bp.route('/dashboard')
def dashboard_overview():
    """Dashboard overview with statistics."""
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())
    month_start = today_start.replace(day=1)

    # Get statistics
    stats = {
        'total_calls': CallLog.query.count(),
        'calls_today': CallLog.query.filter(CallLog.created_at >= today_start).count(),
        'calls_this_week': CallLog.query.filter(CallLog.created_at >= week_start).count(),
        'calls_this_month': CallLog.query.filter(CallLog.created_at >= month_start).count(),
        'escalations_today': CallLog.query.filter(
            CallLog.created_at >= today_start,
            CallLog.escalation_required == True
        ).count(),
        'success_rate': 0
    }

    # Calculate success rate
    total = stats['total_calls']
    if total > 0:
        successful = CallLog.query.filter(CallLog.call_successful == True).count()
        stats['success_rate'] = round((successful / total) * 100, 1)

    # Get calls by division
    divisions = db.session.query(
        CallLog.division,
        db.func.count(CallLog.id)
    ).group_by(CallLog.division).all()
    stats['by_division'] = {d[0]: d[1] for d in divisions}

    # Get recent calls
    recent_calls = CallLog.query.order_by(
        CallLog.created_at.desc()
    ).limit(10).all()

    return render_template('dashboard.html', stats=stats, recent_calls=recent_calls)


@dashboard_bp.route('/calls')
def call_log():
    """Call log table view with filtering and pagination."""
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)

    # Filters
    division = request.args.get('division', '')
    sentiment = request.args.get('sentiment', '')
    caller_sentiment = request.args.get('caller_sentiment', '')
    outcome = request.args.get('outcome', '')
    escalation = request.args.get('escalation', '')
    search = request.args.get('search', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    sort_by = request.args.get('sort', 'created_at')
    sort_order = request.args.get('order', 'desc')

    # Build query
    query = CallLog.query

    # Apply filters
    if division:
        query = query.filter(CallLog.division == division)
    if sentiment:
        query = query.filter(CallLog.user_sentiment == sentiment)
    if caller_sentiment:
        query = query.filter(CallLog.caller_sentiment == caller_sentiment)
    if outcome:
        query = query.filter(CallLog.session_outcome == outcome)
    if escalation == 'true':
        query = query.filter(CallLog.escalation_required == True)
    elif escalation == 'false':
        query = query.filter(CallLog.escalation_required == False)
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            db.or_(
                CallLog.call_id.ilike(search_term),
                CallLog.from_number.ilike(search_term),
                CallLog.to_number.ilike(search_term),
                CallLog.action_items.ilike(search_term)
            )
        )
    if date_from:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(CallLog.created_at >= from_date)
        except ValueError:
            pass
    if date_to:
        try:
            to_date = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(CallLog.created_at < to_date)
        except ValueError:
            pass

    # Apply sorting
    sort_column = getattr(CallLog, sort_by, CallLog.created_at)
    if sort_order == 'asc':
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # Paginate
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    calls = pagination.items

    # Get filter options
    divisions = db.session.query(CallLog.division).distinct().all()
    divisions = sorted([d[0] for d in divisions if d[0]])

    return render_template(
        'call_log.html',
        calls=calls,
        pagination=pagination,
        divisions=divisions,
        filters={
            'division': division,
            'sentiment': sentiment,
            'caller_sentiment': caller_sentiment,
            'outcome': outcome,
            'escalation': escalation,
            'search': search,
            'date_from': date_from,
            'date_to': date_to,
            'sort': sort_by,
            'order': sort_order
        }
    )


@dashboard_bp.route('/calls/<call_id>')
def call_detail(call_id):
    """Individual call detail view."""
    call = CallLog.query.filter_by(call_id=call_id).first_or_404()
    return render_template('call_detail.html', call=call)


@dashboard_bp.route('/automations')
def automations():
    """Automations page with Zapier MCP embed."""
    return render_template('automations.html')


@dashboard_bp.route('/api/calls/<call_id>')
def api_call_detail(call_id):
    """JSON API for single call data (for automation context)."""
    call = CallLog.query.filter_by(call_id=call_id).first()
    if not call:
        return jsonify({'error': 'Call not found'}), 404
    return jsonify(call.to_dict())


@dashboard_bp.route('/api/calls')
def api_calls():
    """JSON API for call data (for AJAX requests)."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)

    query = CallLog.query.order_by(CallLog.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'calls': [call.to_dict() for call in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': pagination.page,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev
    })


@dashboard_bp.route('/api/export/csv')
def export_csv():
    """Export call logs as CSV download."""
    # Get filters from query params
    division = request.args.get('division', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')

    # Build query
    query = CallLog.query.order_by(CallLog.created_at.desc())

    if division:
        query = query.filter(CallLog.division == division)
    if date_from:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(CallLog.created_at >= from_date)
        except ValueError:
            pass
    if date_to:
        try:
            to_date = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(CallLog.created_at < to_date)
        except ValueError:
            pass

    calls = query.all()

    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)

    # Write headers
    writer.writerow(CallLog.csv_headers())

    # Write data
    for call in calls:
        writer.writerow(call.to_csv_row())

    # Create response
    output.seek(0)
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    filename = f"go_eco_call_log_{timestamp}.csv"

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


@dashboard_bp.route('/api/export/sheets', methods=['POST'])
def export_sheets():
    """Export call logs to Google Sheets."""
    if not sheets_service.is_configured():
        return jsonify({
            'success': False,
            'error': 'Google Sheets not configured'
        }), 400

    # Get filters
    data = request.get_json() or {}
    division = data.get('division', '')
    date_from = data.get('date_from', '')
    date_to = data.get('date_to', '')

    # Build query
    query = CallLog.query.order_by(CallLog.created_at.desc())

    if division:
        query = query.filter(CallLog.division == division)
    if date_from:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(CallLog.created_at >= from_date)
        except ValueError:
            pass
    if date_to:
        try:
            to_date = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(CallLog.created_at < to_date)
        except ValueError:
            pass

    calls = query.all()

    if not calls:
        return jsonify({
            'success': False,
            'error': 'No calls to export'
        }), 400

    # Prepare data
    headers = CallLog.csv_headers()
    rows = [call.to_csv_row() for call in calls]

    # Export to sheets
    result = sheets_service.create_spreadsheet(
        title=f"Go Eco Call Log - {datetime.utcnow().strftime('%Y-%m-%d')}",
        headers=headers,
        data=rows
    )

    return jsonify(result)


@dashboard_bp.route('/health')
def health():
    """Health check endpoint."""
    from services.email_service import EmailService
    from services.sms_service import SMSService

    email_service = EmailService()
    sms_service = SMSService()

    config_errors = Config.validate()

    return jsonify({
        "status": "healthy" if not config_errors else "degraded",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "database": {
            "connected": True,
            "total_calls": CallLog.query.count()
        },
        "services": {
            "email": {
                "configured": email_service.is_configured(),
                "provider": "Resend"
            },
            "sms": {
                "configured": sms_service.is_configured(),
                "provider": "Twilio"
            },
            "sheets": {
                "configured": sheets_service.is_configured(),
                "provider": "Google Sheets"
            }
        },
        "config_warnings": config_errors if config_errors else None
    })


@dashboard_bp.route('/api/stats')
def api_stats():
    """API endpoint for dashboard statistics."""
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    stats = {
        'total_calls': CallLog.query.count(),
        'calls_today': CallLog.query.filter(CallLog.created_at >= today_start).count(),
        'escalations_today': CallLog.query.filter(
            CallLog.created_at >= today_start,
            CallLog.escalation_required == True
        ).count()
    }

    return jsonify(stats)
