from unittest.mock import patch

from django.db import DatabaseError
from rest_framework.test import APITestCase


class HealthCheckTests(APITestCase):
    def test_health_is_public_and_reports_database_ok(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_health_reports_unavailable_without_leaking_error_details(self):
        with patch("apps.core.views.connection.cursor", side_effect=DatabaseError("secret host details")):
            response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "degraded", "database": "unavailable"})
        self.assertNotIn("secret", response.content.decode())
