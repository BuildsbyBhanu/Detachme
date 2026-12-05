"""Tests for the authentication endpoints."""
import pytest


class TestRegistration:
    def test_register_success(self, client, test_user_data):
        response = client.post("/api/v1/auth/register", json=test_user_data)
        assert response.status_code == 201
        data = response.json()["data"]
        assert data["user"]["email"] == test_user_data["email"]
        assert "accessToken" in data

    def test_register_duplicate_email(self, client, test_user_data):
        client.post("/api/v1/auth/register", json=test_user_data)
        response = client.post("/api/v1/auth/register", json=test_user_data)
        assert response.status_code == 409

    def test_register_invalid_email(self, client):
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "password123"},
        )
        assert response.status_code == 422

    def test_register_short_password(self, client):
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "shortpw@example.com", "password": "short"},
        )
        assert response.status_code == 422


class TestLogin:
    def test_login_success(self, client, test_user_data):
        client.post("/api/v1/auth/register", json=test_user_data)
        response = client.post("/api/v1/auth/login", json=test_user_data)
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["user"]["email"] == test_user_data["email"]
        assert data["accessToken"]

    def test_login_wrong_password(self, client, test_user_data):
        client.post("/api/v1/auth/register", json=test_user_data)
        response = client.post(
            "/api/v1/auth/login",
            json={"email": test_user_data["email"], "password": "wrongpassword"},
        )
        assert response.status_code == 401

    def test_login_nonexistent_user(self, client):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "ghost@example.com", "password": "password123"},
        )
        assert response.status_code == 401


class TestMe:
    def test_me_with_valid_token(self, client, auth_headers, test_user_data):
        response = client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["data"]["email"] == test_user_data["email"]

    def test_me_without_token(self, client):
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401

    def test_me_with_invalid_token(self, client):
        response = client.get(
            "/api/v1/auth/me", headers={"Authorization": "Bearer invalid-token"}
        )
        assert response.status_code == 401


class TestRateLimiting:
    def test_login_rate_limited(self, client, monkeypatch):
        """Exceeding the login attempt limit returns 429."""
        from app import rate_limit

        monkeypatch.setattr(rate_limit, "auth_limiter", rate_limit.RateLimiter(max_attempts=3, window_seconds=300))

        for _ in range(3):
            client.post(
                "/api/v1/auth/login",
                json={"email": "ratelimit@example.com", "password": "whatever1"},
            )
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit@example.com", "password": "whatever1"},
        )
        assert response.status_code == 429
