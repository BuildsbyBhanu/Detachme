"""Tests for privacy settings, data export, and account deletion."""
import pytest


class TestPrivacySettings:
    def test_get_settings_defaults(self, client, auth_headers):
        response = client.get("/api/v1/privacy/settings", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["data_retention_days"] > 0
        assert data["theme"] in ("light", "dark", "system")

    def test_update_settings_round_trip(self, client, auth_headers):
        response = client.put(
            "/api/v1/privacy/settings",
            json={"theme": "dark", "data_retention_days": 90},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["data"]["theme"] == "dark"

        response = client.get("/api/v1/privacy/settings", headers=auth_headers)
        assert response.json()["data"]["theme"] == "dark"
        assert response.json()["data"]["data_retention_days"] == 90

    def test_update_settings_rejects_bad_theme(self, client, auth_headers):
        response = client.put(
            "/api/v1/privacy/settings",
            json={"theme": "hotpink"},
            headers=auth_headers,
        )
        assert response.status_code in (400, 422)

    def test_update_settings_rejects_bad_retention(self, client, auth_headers):
        response = client.put(
            "/api/v1/privacy/settings",
            json={"data_retention_days": 0},
            headers=auth_headers,
        )
        assert response.status_code in (400, 422)


class TestDataExport:
    def test_export_returns_all_sections(self, client, auth_headers):
        response = client.get("/api/v1/privacy/export", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()["data"]
        for section in ("account", "privacy_settings", "discovered_accounts", "scans"):
            assert section in data
        # Export must not contain credentials
        raw = str(data)
        assert "hashed_password" not in raw
        assert "encrypted_credentials" not in raw


class TestAccountDeletion:
    def test_delete_account_requires_confirmation_code(self, client, auth_headers, test_user_data):
        me = client.get("/api/v1/auth/me", headers=auth_headers).json()["data"]
        response = client.post(
            "/api/v1/privacy/delete-account",
            json={
                "email": test_user_data["email"],
                "userId": me["id"],
                "confirmationCode": "WRONGCODE",
            },
            headers=auth_headers,
        )
        assert response.status_code == 403

    def test_request_code_and_full_deletion(self, client, auth_headers, test_user_data):
        me = client.get("/api/v1/auth/me", headers=auth_headers).json()["data"]

        code_response = client.post(
            "/api/v1/privacy/delete-account/request-code", headers=auth_headers
        )
        assert code_response.status_code == 200
        code = code_response.json()["data"].get("confirmationCode") or code_response.json()["data"].get("code")

        response = client.post(
            "/api/v1/privacy/delete-account",
            json={
                "email": test_user_data["email"],
                "userId": me["id"],
                "confirmationCode": code,
            },
            headers=auth_headers,
        )
        assert response.status_code == 200

        # The user is gone: login must now fail
        login = client.post("/api/v1/auth/login", json=test_user_data)
        assert login.status_code == 401

    def test_delete_account_email_mismatch(self, client, auth_headers, test_user_data):
        me = client.get("/api/v1/auth/me", headers=auth_headers).json()["data"]
        code_response = client.post(
            "/api/v1/privacy/delete-account/request-code", headers=auth_headers
        )
        code = code_response.json()["data"].get("confirmationCode") or code_response.json()["data"].get("code")
        response = client.post(
            "/api/v1/privacy/delete-account",
            json={
                "email": "someone-else@example.com",
                "userId": me["id"],
                "confirmationCode": code,
            },
            headers=auth_headers,
        )
        assert response.status_code == 403


class TestDashboard:
    def test_stats_require_auth(self, client):
        assert client.get("/api/v1/dashboard/stats").status_code == 401

    def test_stats_for_new_user(self, client, auth_headers):
        response = client.get("/api/v1/dashboard/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["totalAccounts"] == 0
