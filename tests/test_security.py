"""Security-focused tests: isolation, headers, demo gating, token crypto."""
import pytest


class TestDemoGating:
    def test_demo_endpoints_blocked_in_non_debug(self, client, monkeypatch):
        from app.config import settings
        monkeypatch.setattr(settings, "DEBUG", False)
        assert client.get("/api/v1/demo/services").status_code == 403
        assert client.post("/api/v1/demo/seed-services").status_code == 403
        assert client.post("/api/v1/demo/reset-demo").status_code == 403


class TestTokenCrypto:
    def test_encrypt_decrypt_round_trip(self):
        from app.token_crypto import encrypt_credentials, decrypt_credentials

        payload = {"refresh_token": "secret-token-abc", "expires_at": 1234567890}
        encrypted = encrypt_credentials(payload)
        assert "secret-token-abc" not in encrypted
        assert decrypt_credentials(encrypted) == payload

    def test_ciphertext_differs_for_same_input(self):
        from app.token_crypto import encrypt_credentials

        payload = {"refresh_token": "same-token"}
        assert encrypt_credentials(payload) != encrypt_credentials(payload)


class TestPasswordHashing:
    def test_passwords_are_hashed_not_plaintext(self, db, test_user_data):
        from app.models.user import User

        user = db.query(User).filter(User.email == test_user_data["email"]).first()
        if user is None:
            # In case this test runs before auth fixtures created the user
            from app.security import hash_password
            user = User(email=test_user_data["email"], hashed_password=hash_password(test_user_data["password"]))
            db.add(user)
            db.commit()
            db.refresh(user)
        assert user.hashed_password != test_user_data["password"]
        assert user.hashed_password.startswith("$2")  # bcrypt prefix

    def test_verify_password_correct_and_wrong(self):
        from app.security import hash_password, verify_password

        hashed = hash_password("correct-horse-battery")
        assert verify_password("correct-horse-battery", hashed)
        assert not verify_password("wrong-password", hashed)


class TestResponseWrapper:
    def test_success_wrapped_in_data(self, client, auth_headers):
        response = client.get("/api/v1/auth/me", headers=auth_headers)
        body = response.json()
        assert "data" in body

    def test_error_not_wrapped_has_detail(self, client):
        response = client.get("/api/v1/auth/me")
        body = response.json()
        assert "detail" in body
