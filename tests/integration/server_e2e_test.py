"""
Integration tests for FastAPI REST & WebSocket Backend API endpoints.
"""

import sys
import os
import pytest
from fastapi.testclient import TestClient

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.main import app

client = TestClient(app)


def test_health_check_endpoint():
    """Test GET /api/health endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "service" in data


def test_get_workorders_endpoint():
    """Test GET /api/workorders endpoint."""
    response = client.get("/api/workorders")
    assert response.status_code == 200
    work_orders = response.json()
    assert isinstance(work_orders, list)
    assert len(work_orders) > 0
    wo001 = next((w for w in work_orders if w["work_order_id"] == "WO001"), None)
    assert wo001 is not None
    assert "location_details" in wo001


def test_post_safetycheck_endpoint():
    """Test POST /api/safetycheck endpoint."""
    payload = {
        "workOrderDetails": {
            "work_order_id": "WO001",
            "scheduled_start_timestamp": "2025-01-20T08:00:00",
            "location_details": {
                "latitude": -37.976034,
                "longitude": 145.215764
            }
        },
        "agentFramework": "GCP_VertexAI_AgentPlatform",
        "modelName": "gemini-2.0-flash"
    }
    response = client.post("/api/safetycheck", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert "safetyCheckResponse" in data
    assert "<h1>Safety Report for Work Order WO001</h1>" in data["safetyCheckResponse"]


def test_websocket_safetycheck_endpoint():
    """Test WebSocket /ws/safetycheck streaming endpoint."""
    with client.websocket_connect("/ws/safetycheck") as websocket:
        payload = {
            "workOrderDetails": {
                "work_order_id": "WO002",
                "scheduled_start_timestamp": "2025-01-20T09:00:00",
                "location_details": {
                    "latitude": -37.915843,
                    "longitude": 145.121741
                }
            },
            "modelName": "gemini-2.0-flash"
        }
        websocket.send_json(payload)
        
        messages = []
        # Receive streamed messages
        for _ in range(6):
            data = websocket.receive_json()
            messages.append(data)
            if data.get("message", {}).get("type") == "final":
                break
                
        assert len(messages) > 0
        final_msg = next((m for m in messages if m.get("message", {}).get("type") == "final"), None)
        assert final_msg is not None
        assert final_msg["message"]["status"] == "COMPLETED"
        assert "WO002" in final_msg["message"]["safetyCheckResponse"]


def test_a2ui_rest_endpoint():
    """Test POST /api/a2uicheck endpoint."""
    client = TestClient(app)
    response = client.post("/api/a2uicheck")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert "a2ui-container" in data["safetyCheckResponse"]
    assert data["agentFramework"] == "Google_ADK_A2UI"


def test_a2a_agent_card_discovery():
    """Test GET /.well-known/agent.json returns RFC 8615 metadata."""
    response = client.get("/.well-known/agent.json")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "GCP Field Workforce Safety AI Assistant"
    assert "capabilities" in data
    assert "skills" in data
    assert len(data["skills"]) > 0


def test_a2a_rpc_endpoint_execution():
    """Test POST /a2a-rpc/ endpoint mounts correctly and executes message/send RPC without 404 or hanging."""
    import time
    start_time = time.time()
    rpc_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "message/send",
        "params": {
            "message": {
                "messageId": "test-msg-123",
                "role": "user",
                "parts": [{"text": "Generate safety briefing for WO001"}]
            }
        }
    }
    response = client.post("/a2a-rpc/", json=rpc_payload)
    elapsed_time = time.time() - start_time
    assert elapsed_time < 60.0, f"A2A RPC endpoint execution timed out / hung for {elapsed_time:.2f}s (exceeded 60.0s SLA due to hanging backend/Firestore queries)"
    assert response.status_code == 200, f"Expected 200 from /a2a-rpc/, got {response.status_code}"
    data = response.json()
    assert "result" in data or "error" in data
    if "result" in data:
        assert "id" in data["result"]
        assert data["result"]["kind"] == "task"

