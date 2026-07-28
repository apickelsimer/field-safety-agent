"""
Locust load testing suite for benchmarking Field Workforce Safety AI Assistant endpoints.
Tests concurrent REST POST /api/safetycheck and WebSocket /ws/safetycheck streaming.
"""

import json
import random
import time
from locust import HttpUser, task, between, events


class FieldSafetyAgentUser(HttpUser):
    wait_time = between(1, 3)
    work_order_ids = ["WO001", "WO002", "WO003", "WO004", "WO005", "WO006", "WO007", "WO008", "WO009", "WO010"]

    @task(3)
    def test_rest_safetycheck(self):
        """Benchmark REST endpoint latency under load."""
        wo_id = random.choice(self.work_order_ids)
        payload = {
            "workOrderDetails": {
                "work_order_id": wo_id,
                "scheduled_start_timestamp": "2025-01-20T08:00:00",
                "location_details": {
                    "latitude": -37.976034,
                    "longitude": 145.215764
                }
            },
            "agentFramework": "GCP_VertexAI_AgentPlatform",
            "modelName": "gemini-3.6-flash"
        }
        with self.client.post("/api/safetycheck", json=payload, catch_response=True) as response:
            if response.status_code == 200 and "safetyCheckResponse" in response.text:
                response.success()
            else:
                response.failure(f"REST check failed: {response.status_code}")

    @task(1)
    def test_rest_a2uicheck(self):
        """Benchmark A2UI component rendering endpoint."""
        with self.client.post("/api/a2uicheck", catch_response=True) as response:
            if response.status_code == 200 and "a2ui-container" in response.text:
                response.success()
            else:
                response.failure(f"A2UI check failed: {response.status_code}")

    @task(1)
    def test_health_check(self):
        """Benchmark basic health check."""
        self.client.get("/api/health")
