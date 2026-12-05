"""Tests for the Gmail OAuth endpoints (unconfigured-credential paths)."""
import pytest


class TestGmailUnconfigured:
    """Without GMAIL_CLIENT_ID/SECRET the endpoints must fail explicitly,
    never simulate success."""

    def test_auth_url_returns_503_when_unconfigured(self, client, auth_headers, monkeypatch):
        from app.config import settings
        monkeypatch.setattr(settings, "GMAIL_CLIENT_ID", None)
        monkeypatch.setattr(settings, "GMAIL_CLIENT_SECRET", None)
        response = client.get("/api/v1/auth/gmail/url", headers=auth_headers)
        assert response.status_code == 503
        assert "GMAIL_CLIENT_ID" in response.json()["detail"]

    def test_gmail_status_disconnected(self, client, auth_headers):
        response = client.get("/api/v1/gmail/status", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["connected"] is False

    def test_gmail_connection_404_when_none(self, client, auth_headers):
        response = client.get("/api/v1/gmail/connection", headers=auth_headers)
        assert response.status_code == 404

    def test_gmail_connect_requires_code(self, client, auth_headers):
        response = client.post("/api/v1/gmail/connect", json={}, headers=auth_headers)
        assert response.status_code == 422

    def test_gmail_connect_503_when_unconfigured(self, client, auth_headers, monkeypatch):
        from app.config import settings
        monkeypatch.setattr(settings, "GMAIL_CLIENT_ID", None)
        monkeypatch.setattr(settings, "GMAIL_CLIENT_SECRET", None)
        response = client.post(
            "/api/v1/gmail/connect",
            json={"code": "some-auth-code"},
            headers=auth_headers,
        )
        assert response.status_code == 503

    def test_gmail_disconnect_when_not_connected(self, client, auth_headers):
        # Disconnecting without a connection is a 404 (nothing to remove)
        response = client.delete("/api/v1/gmail/disconnect", headers=auth_headers)
        assert response.status_code == 404

    def test_gmail_endpoints_require_auth(self, client):
        for method, path in [
            ("get", "/api/v1/gmail/status"),
            ("get", "/api/v1/gmail/connection"),
            ("post", "/api/v1/gmail/connect"),
            ("delete", "/api/v1/gmail/disconnect"),
        ]:
            response = getattr(client, method)(path)
            assert response.status_code == 401, f"{method.upper()} {path} should require auth"


class TestGmailStateSigning:
    def test_state_round_trip(self, monkeypatch):
        from app.routers.gmail import _sign_state, _verify_state

        user_id = "12345678-1234-5678-1234-567812345678"
        state = _sign_state(user_id)
        assert _verify_state(state) == user_id

    def test_state_rejects_tampering(self):
        from app.routers.gmail import _sign_state, _verify_state

        state = _sign_state("12345678-1234-5678-1234-567812345678")
        assert _verify_state(state[:-5] + "XXXXX") is None
        assert _verify_state("garbage") is None
        assert _verify_state("") is None

    def test_state_expires(self):
        import jwt
        from datetime import datetime, timedelta, timezone
        from app.routers.gmail import _verify_state
        from app.config import settings

        expired = jwt.encode(
            {
                "sub": "12345678-1234-5678-1234-567812345678",
                "nonce": "abc",
                "iat": datetime.now(timezone.utc) - timedelta(seconds=1200),
                "exp": datetime.now(timezone.utc) - timedelta(seconds=600),
            },
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM,
        )
        assert _verify_state(expired) is None
