"""
API Integration Tests for the AI Tax Advisor Backend.

Tests cover authentication, profile management, tax calculation,
and chat session endpoints using FastAPI's TestClient.
"""

import unittest
import sys
import os

# Ensure backend directory is in the path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine

class TestAuthEndpoints(unittest.TestCase):
    """Tests for /api/auth/* endpoints."""
    
    @classmethod
    def setUpClass(cls):
        """Create a fresh test database and initialize the test client."""
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.test_email = "testuser_api@example.com"
        cls.test_password = "securepass123"
        cls.test_name = "Test User API"
    
    def test_01_register_success(self):
        """POST /api/auth/register — should create a new user and return 201."""
        response = self.client.post("/api/auth/register", json={
            "email": self.test_email,
            "password": self.test_password,
            "full_name": self.test_name,
        })
        self.assertIn(response.status_code, [200, 201])
        data = response.json()
        self.assertEqual(data["email"], self.test_email)
        self.assertEqual(data["full_name"], self.test_name)
        self.assertIn("id", data)
    
    def test_02_register_duplicate_email(self):
        """POST /api/auth/register — duplicate email should return 400."""
        response = self.client.post("/api/auth/register", json={
            "email": self.test_email,
            "password": "anotherpassword",
            "full_name": "Duplicate User",
        })
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn("already registered", data["detail"].lower())
    
    def test_03_login_success(self):
        """POST /api/auth/login — valid credentials should return a JWT token."""
        response = self.client.post("/api/auth/login", data={
            "username": self.test_email,
            "password": self.test_password,
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("access_token", data)
        self.assertEqual(data["token_type"], "bearer")
        self.__class__.token = data["access_token"]
    
    def test_04_login_invalid_password(self):
        """POST /api/auth/login — wrong password should return 401."""
        response = self.client.post("/api/auth/login", data={
            "username": self.test_email,
            "password": "wrongpassword",
        })
        self.assertEqual(response.status_code, 401)
    
    def test_05_get_me_authenticated(self):
        """GET /api/auth/me — with valid token should return user info."""
        response = self.client.get("/api/auth/me", headers={
            "Authorization": f"Bearer {self.__class__.token}"
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["email"], self.test_email)
    
    def test_06_get_me_unauthenticated(self):
        """GET /api/auth/me — without token should return 401."""
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)
        
    def test_register_password_too_short(self):
        """POST /api/auth/register — too short password should return 422 validation error."""
        response = self.client.post("/api/auth/register", json={
            "email": "shortpass@example.com",
            "password": "123",  # Less than 6 chars
            "full_name": "Short Pass User",
        })
        self.assertEqual(response.status_code, 422)


class TestProfileEndpoints(unittest.TestCase):
    """Tests for /api/profile/* endpoints."""
    
    @classmethod
    def setUpClass(cls):
        """Register and login a test user to get a valid token."""
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.test_email = "profile_test@example.com"
        cls.test_password = "profilepass123"
        
        # Register
        cls.client.post("/api/auth/register", json={
            "email": cls.test_email,
            "password": cls.test_password,
            "full_name": "Profile Test User",
        })
        
        # Login
        login_resp = cls.client.post("/api/auth/login", data={
            "username": cls.test_email,
            "password": cls.test_password,
        })
        cls.token = login_resp.json()["access_token"]
        cls.headers = {"Authorization": f"Bearer {cls.token}"}
    
    def test_01_get_profile_default(self):
        """GET /api/profile — should return a default profile with zero values."""
        response = self.client.get("/api/profile", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["gross_salary"], 0.0)
        self.assertEqual(data["assessment_year"], "AY 2026-27")
    
    def test_02_update_profile(self):
        """PUT /api/profile — should update and return the modified profile."""
        response = self.client.put("/api/profile", headers=self.headers, json={
            "gross_salary": 1500000.0,
            "hra_received": 300000.0,
            "rent_paid": 240000.0,
            "metro_city": True,
            "sec_80c": 150000.0,
            "sec_80d": 25000.0,
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["gross_salary"], 1500000.0)
        self.assertEqual(data["hra_received"], 300000.0)
        self.assertTrue(data["metro_city"])
    
    def test_03_calculate_tax(self):
        """GET /api/profile/calculate — should return old/new regime comparison."""
        response = self.client.get("/api/profile/calculate", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Verify response structure
        self.assertIn("old_regime", data)
        self.assertIn("new_regime", data)
        self.assertIn("recommended_regime", data)
        self.assertIn("difference", data)
        self.assertIn("hra_exemption", data)
        
        # Verify both regimes have required fields
        for regime_key in ["old_regime", "new_regime"]:
            regime = data[regime_key]
            self.assertIn("gross_income", regime)
            self.assertIn("standard_deduction", regime)
            self.assertIn("taxable_income", regime)
            self.assertIn("total_tax", regime)
            self.assertIn("slabs", regime)
            self.assertGreater(regime["total_tax"], 0)
    
    def test_04_calculate_tax_unauthenticated(self):
        """GET /api/profile/calculate — without token should return 401."""
        response = self.client.get("/api/profile/calculate")
        self.assertEqual(response.status_code, 401)


class TestHealthEndpoint(unittest.TestCase):
    """Tests for /api/health endpoint."""
    
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
    
    def test_health_check(self):
        """GET /api/health — should return system health status."""
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["service"], "ai-tax-advisor-india")
        self.assertIn("observability", data)
        obs = data["observability"]
        self.assertIn("langsmith_tracing_enabled", obs)
        self.assertIn("langsmith_api_key_set", obs)
        self.assertIn("langsmith_project", obs)


class TestChatSessionEndpoints(unittest.TestCase):
    """Tests for /api/chat/* endpoints."""
    
    @classmethod
    def setUpClass(cls):
        """Register and login a test user."""
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.test_email = "chat_test@example.com"
        cls.test_password = "chatpass123"
        
        cls.client.post("/api/auth/register", json={
            "email": cls.test_email,
            "password": cls.test_password,
            "full_name": "Chat Test User",
        })
        
        login_resp = cls.client.post("/api/auth/login", data={
            "username": cls.test_email,
            "password": cls.test_password,
        })
        cls.token = login_resp.json()["access_token"]
        cls.headers = {"Authorization": f"Bearer {cls.token}"}
    
    def test_01_create_session(self):
        """POST /api/chat/sessions — should create a new chat session."""
        response = self.client.post(
            "/api/chat/sessions?session_id=test_session_1",
            headers=self.headers
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("id", data)
        self.assertIn("title", data)
    
    def test_02_get_sessions(self):
        """GET /api/chat/sessions — should return list of user sessions."""
        response = self.client.get("/api/chat/sessions", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsInstance(data, list)
    
    def test_03_get_session_not_found(self):
        """GET /api/chat/sessions/{id} — non-existent session should return 404."""
        response = self.client.get(
            "/api/chat/sessions/nonexistent_session_999",
            headers=self.headers
        )
        self.assertEqual(response.status_code, 404)
        
    def test_send_message_too_long(self):
        """POST /api/chat/sessions/{id}/message — message >2000 chars should return 422 validation error."""
        long_msg = "x" * 2001
        response = self.client.post(
            "/api/chat/sessions/test_session_1/message",
            headers=self.headers,
            json={"message": long_msg}
        )
        self.assertEqual(response.status_code, 422)

    def test_rate_limiting_chat(self):
        """POST /api/chat/sessions/{id}/message — triggers 429 after exceeding limit."""
        from app.main import chat_rate_limiter
        original_limit = chat_rate_limiter.requests_limit
        # Temporarily restrict limit to 2 for fast testing
        chat_rate_limiter.requests_limit = 2
        try:
            # Hit 1
            self.client.post(
                "/api/chat/sessions/test_session_1/message",
                headers=self.headers,
                json={"message": "Hello 1"}
            )
            # Hit 2
            self.client.post(
                "/api/chat/sessions/test_session_1/message",
                headers=self.headers,
                json={"message": "Hello 2"}
            )
            # Hit 3 (should trigger 429)
            resp3 = self.client.post(
                "/api/chat/sessions/test_session_1/message",
                headers=self.headers,
                json={"message": "Hello 3"}
            )
            self.assertEqual(resp3.status_code, 429)
            self.assertIn("too many chat messages", resp3.json()["detail"].lower())
        finally:
            chat_rate_limiter.requests_limit = original_limit


if __name__ == "__main__":
    unittest.main()
