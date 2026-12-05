"""Tests for the scan endpoints and the scan pipeline (mocked Gmail client)."""
import pytest
from unittest.mock import patch, MagicMock

from app.models.scan import Scan, ScanStatus
from app.models.user import User


class TestScanCRUD:
    def test_create_scan_starts_pending(self, client, auth_headers):
        response = client.post(
            "/api/v1/scans", json={"scanType": "quick_scan"}, headers=auth_headers
        )
        assert response.status_code == 201
        scan = response.json()["data"]
        assert scan["status"] in ("pending", "running", "failed")
        assert scan["scanType"] == "quick_scan"

    def test_list_scans(self, client, auth_headers):
        response = client.get("/api/v1/scans", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()["data"]
        assert "items" in data and "total" in data

    def test_scans_require_auth(self, client):
        assert client.get("/api/v1/scans").status_code == 401
        assert client.post("/api/v1/scans", json={"scanType": "full_scan"}).status_code == 401

    def test_get_scan_of_other_user_denied(self, client, db, auth_headers):
        """A scan belonging to another user must not be readable (404, not 403 leakage)."""
        other_user = User(
            email="other-user@example.com", hashed_password="x" * 60
        )
        db.add(other_user)
        db.commit()
        db.refresh(other_user)
        scan = Scan(
            user_id=other_user.id, scan_type="full_scan", status=ScanStatus.PENDING
        )
        db.add(scan)
        db.commit()
        db.refresh(scan)

        response = client.get(f"/api/v1/scans/{scan.id}", headers=auth_headers)
        assert response.status_code == 404

    def test_cancel_scan(self, client, db, auth_headers, test_user_data):
        me = client.get("/api/v1/auth/me", headers=auth_headers).json()["data"]
        user = db.query(User).filter(User.email == test_user_data["email"]).first()
        scan = Scan(user_id=user.id, scan_type="full_scan", status=ScanStatus.RUNNING)
        db.add(scan)
        db.commit()
        db.refresh(scan)

        response = client.post(f"/api/v1/scans/{scan.id}/cancel", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "cancelled"


class TestScanPipeline:
    def test_pipeline_fails_cleanly_without_gmail(self, db, test_user_data):
        """With no Gmail connection, run_scan marks the scan failed with a
        user-safe message — never a token or stack trace."""
        from app.services.scan_pipeline import run_scan

        user = db.query(User).filter(User.email == test_user_data["email"]).first()
        scan = Scan(user_id=user.id, scan_type="full_scan", status=ScanStatus.PENDING)
        db.add(scan)
        db.commit()
        db.refresh(scan)
        scan_id = scan.id

        run_scan(scan_id)  # uses its own DB session

        db.expire_all()
        finished = db.query(Scan).filter(Scan.id == scan_id).first()
        assert finished.status == ScanStatus.FAILED
        assert "Gmail" in (finished.error_message or "")
        # No secrets in the error message
        assert "token" not in (finished.error_message or "").lower()
        assert "Bearer" not in (finished.error_message or "")

    def test_pipeline_processes_messages(self, db, test_user_data, auth_headers):
        """With a mocked Gmail client, the pipeline discovers senders/accounts."""
        from app.services import scan_pipeline

        user = db.query(User).filter(User.email == test_user_data["email"]).first()

        # Simulate an existing connected Gmail account
        from app.models.gmail_connection import GmailConnection
        from app.token_crypto import encrypt_credentials
        from datetime import datetime, timedelta, timezone

        conn = GmailConnection(
            user_id=user.id,
            google_email=test_user_data["email"],
            encrypted_credentials=encrypt_credentials(
                {"refresh_token": "fake-refresh", "expires_at": None, "scopes": ["https://www.googleapis.com/auth/gmail.readonly"]}
            ),
            connected_at=datetime.now(timezone.utc),
        )
        db.add(conn)
        db.commit()

        scan = Scan(user_id=user.id, scan_type="quick_scan", status=ScanStatus.PENDING)
        db.add(scan)
        db.commit()
        db.refresh(scan)
        scan_id = scan.id

        # Shape matches what GmailClient.get_message_metadata returns
        # (normalized flat headers + received_at), not the raw Gmail API payload.
        fake_message = {
            "id": "msg-1",
            "thread_id": "t1",
            "labels": [],
            "headers": {
                "From": "Netflix <info@netflix.com>",
                "To": test_user_data["email"],
                "Subject": "Welcome to Netflix",
            },
            "received_at": datetime.utcnow(),
            "snippet": "Welcome to Netflix! Your account is ready."[:200],
        }

        fake_tokens = scan_pipeline.gmail_client.OAuthTokens(
            access_token="fake-access",
            refresh_token="fake-refresh",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            scopes=["https://www.googleapis.com/auth/gmail.readonly"],
        )

        with patch.object(scan_pipeline.gmail_client, "refresh_access_token", return_value=fake_tokens), \
             patch.object(scan_pipeline.GmailClient, "list_message_ids", return_value=[{"id": "msg-1", "threadId": "t1"}]), \
             patch.object(scan_pipeline.GmailClient, "get_message_metadata", return_value=fake_message):
            scan_pipeline.run_scan(scan_id)

        db.expire_all()
        finished = db.query(Scan).filter(Scan.id == scan_id).first()
        assert finished.status == ScanStatus.COMPLETED, finished.error_message
        results = finished.results or {}
        assert results.get("processedMessages") == 1
        assert results.get("totalMessages") == 1
        assert results.get("emailSenders", 0) >= 1

        # The netflix.com sender should have been recorded
        from app.models.email_sender import EmailSender
        sender = db.query(EmailSender).filter(EmailSender.sender_domain == "netflix.com").first()
        assert sender is not None

        # Cleanup the connection so other tests are unaffected
        db.query(GmailConnection).delete()
        db.commit()
