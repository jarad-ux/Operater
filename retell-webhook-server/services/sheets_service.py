"""
Google Sheets export service for call log data.
"""

import json
from typing import List, Optional
from config import Config
from utils.logger import get_logger

logger = get_logger('retell_webhook.sheets')


class SheetsService:
    """Handles exporting call data to Google Sheets."""

    def __init__(self):
        """Initialize the Sheets service with Google credentials."""
        self.credentials_json = Config.GOOGLE_SHEETS_CREDENTIALS
        self.credentials = None
        self.service = None

        if self.credentials_json:
            try:
                self._initialize_service()
                logger.info("Google Sheets service initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Google Sheets: {e}")
        else:
            logger.warning("Google Sheets not configured - export will not be available")

    def _initialize_service(self):
        """Initialize the Google Sheets API service."""
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        # Parse credentials JSON
        if isinstance(self.credentials_json, str):
            creds_dict = json.loads(self.credentials_json)
        else:
            creds_dict = self.credentials_json

        # Create credentials
        self.credentials = service_account.Credentials.from_service_account_info(
            creds_dict,
            scopes=[
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive.file'
            ]
        )

        # Build service
        self.service = build('sheets', 'v4', credentials=self.credentials)
        self.drive_service = build('drive', 'v3', credentials=self.credentials)

    def is_configured(self) -> bool:
        """Check if Sheets service is properly configured."""
        return self.service is not None

    def create_spreadsheet(
        self,
        title: str,
        headers: List[str],
        data: List[List],
        share_with: Optional[List[str]] = None
    ) -> dict:
        """
        Create a new Google Spreadsheet with the given data.

        Args:
            title: Spreadsheet title
            headers: Column headers
            data: List of rows (each row is a list of values)
            share_with: Optional list of email addresses to share with

        Returns:
            dict with 'success', 'spreadsheet_id', 'url', or 'error'
        """
        if not self.is_configured():
            return {
                'success': False,
                'error': 'Google Sheets service not configured'
            }

        try:
            # Create spreadsheet
            spreadsheet = {
                'properties': {
                    'title': title
                },
                'sheets': [{
                    'properties': {
                        'title': 'Call Log',
                        'gridProperties': {
                            'frozenRowCount': 1
                        }
                    }
                }]
            }

            result = self.service.spreadsheets().create(
                body=spreadsheet
            ).execute()

            spreadsheet_id = result['spreadsheetId']
            logger.info(f"Created spreadsheet: {spreadsheet_id}")

            # Prepare data with headers
            all_data = [headers] + data

            # Write data
            body = {
                'values': all_data
            }

            self.service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range='Call Log!A1',
                valueInputOption='RAW',
                body=body
            ).execute()

            logger.info(f"Wrote {len(data)} rows to spreadsheet")

            # Format headers (bold)
            requests = [
                {
                    'repeatCell': {
                        'range': {
                            'sheetId': 0,
                            'startRowIndex': 0,
                            'endRowIndex': 1
                        },
                        'cell': {
                            'userEnteredFormat': {
                                'backgroundColor': {'red': 0.2, 'green': 0.4, 'blue': 0.2},
                                'textFormat': {
                                    'bold': True,
                                    'foregroundColor': {'red': 1, 'green': 1, 'blue': 1}
                                }
                            }
                        },
                        'fields': 'userEnteredFormat(backgroundColor,textFormat)'
                    }
                },
                {
                    'autoResizeDimensions': {
                        'dimensions': {
                            'sheetId': 0,
                            'dimension': 'COLUMNS',
                            'startIndex': 0,
                            'endIndex': len(headers)
                        }
                    }
                }
            ]

            self.service.spreadsheets().batchUpdate(
                spreadsheetId=spreadsheet_id,
                body={'requests': requests}
            ).execute()

            # Share spreadsheet if emails provided
            if share_with:
                for email in share_with:
                    try:
                        self.drive_service.permissions().create(
                            fileId=spreadsheet_id,
                            body={
                                'type': 'user',
                                'role': 'writer',
                                'emailAddress': email
                            },
                            sendNotificationEmail=True
                        ).execute()
                        logger.info(f"Shared spreadsheet with {email}")
                    except Exception as e:
                        logger.warning(f"Failed to share with {email}: {e}")

            # Make publicly viewable with link
            try:
                self.drive_service.permissions().create(
                    fileId=spreadsheet_id,
                    body={
                        'type': 'anyone',
                        'role': 'reader'
                    }
                ).execute()
                logger.info("Made spreadsheet publicly viewable")
            except Exception as e:
                logger.warning(f"Failed to make public: {e}")

            url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}"

            return {
                'success': True,
                'spreadsheet_id': spreadsheet_id,
                'url': url,
                'rows_written': len(data)
            }

        except Exception as e:
            logger.error(f"Failed to create spreadsheet: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    def append_to_spreadsheet(
        self,
        spreadsheet_id: str,
        data: List[List]
    ) -> dict:
        """
        Append data to an existing spreadsheet.

        Args:
            spreadsheet_id: The spreadsheet ID
            data: List of rows to append

        Returns:
            dict with 'success' and details or 'error'
        """
        if not self.is_configured():
            return {
                'success': False,
                'error': 'Google Sheets service not configured'
            }

        try:
            body = {
                'values': data
            }

            result = self.service.spreadsheets().values().append(
                spreadsheetId=spreadsheet_id,
                range='Call Log!A:A',
                valueInputOption='RAW',
                insertDataOption='INSERT_ROWS',
                body=body
            ).execute()

            updates = result.get('updates', {})

            return {
                'success': True,
                'rows_appended': updates.get('updatedRows', len(data))
            }

        except Exception as e:
            logger.error(f"Failed to append to spreadsheet: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
