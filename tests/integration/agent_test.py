"""
Integration tests for ADK and A2UI Agent workflow execution.
"""

import sys
import os
import pytest

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.agent import root_agent
from app.adk_agent import ADKFieldSafetySupervisor
from app.a2ui_platform import A2UIFieldSafetyAgent


def test_agent_initialization():
    """Test ADK root agent export and attributes."""
    assert root_agent is not None
    assert hasattr(root_agent, "name")
    assert root_agent.name == "field_workforce_safety_supervisor"


def test_agent_workflow_execution_wo001():
    """Test ADK workflow execution for Work Order WO001."""
    supervisor = ADKFieldSafetySupervisor()
    sample_wo = {
        "work_order_id": "WO001",
        "scheduled_start_timestamp": "2025-01-20T08:00:00",
        "location_details": {
            "location_name": "Dandenong Substation",
            "latitude": -37.976034,
            "longitude": 145.215764
        }
    }
    
    events = list(supervisor.run_workflow(sample_wo))
    assert len(events) >= 5
    
    trace_types = [e.get("content", {}).get("trace", {}).get("orchestrationTrace", {}).get("invocationInput", {}).get("invocationType") for e in events if e.get("type") == "trace"]
    assert "ADK_SUPERVISOR_AGENT" in trace_types
    assert "ADK_TOOL_fetch_location_alerts" in trace_types
    assert "ADK_TOOL_fetch_weather_forecast" in trace_types
    assert "ADK_TOOL_fetch_emergency_alerts" in trace_types

    final_event = next((e for e in events if e.get("type") == "final"), None)
    assert final_event is not None
    assert final_event["status"] == "COMPLETED"
    
    html_report = final_event["safetyCheckResponse"]
    assert "<h1>Safety Report for Work Order WO001</h1>" in html_report
    assert "<h2>Location Alerts</h2>" in html_report
    assert "<h2>Weather Forecast</h2>" in html_report
    assert "<h2>Emergency Alerts</h2>" in html_report
    assert "<h2>Safety Recommendations</h2>" in html_report


def test_agent_workflow_execution_wo004_high_priority():
    """Test ADK workflow execution for Emergency Repair Work Order WO004."""
    supervisor = ADKFieldSafetySupervisor()
    sample_wo = {
        "work_order_id": "WO004",
        "scheduled_start_timestamp": "2025-01-20T08:00:00",
        "location_details": {
            "location_name": "Noble Park Substation",
            "latitude": -37.967140,
            "longitude": 145.176486
        }
    }
    
    events = list(supervisor.run_workflow(sample_wo))
    final_event = next((e for e in events if e.get("type") == "final"), None)
    assert final_event is not None
    assert "<h1>Safety Report for Work Order WO004</h1>" in final_event["safetyCheckResponse"]


def test_a2ui_agent_workflow_execution():
    """Test native A2UI workflow execution."""
    agent = A2UIFieldSafetyAgent()
    events = list(agent.run_workflow())
    
    assert len(events) >= 2
    assert events[0]["type"] == "trace"
    
    final_event = events[-1]
    assert final_event["type"] == "final"
    assert "a2ui-container" in final_event["safetyCheckResponse"]
    assert "<a2ui-json>" in final_event["safetyCheckResponse"]
    assert isinstance(final_event["a2uiPayload"], list)


def test_a2ui_agent_wo004_briefing_generation():
    """Test A2UI workflow execution specifically for WO004 at Noble Park Substation."""
    agent = A2UIFieldSafetyAgent()
    sample_wo = {
        "work_order_id": "WO004",
        "location_details": {
            "location_name": "Noble Park Substation"
        }
    }
    events = list(agent.run_workflow(sample_wo))
    final_event = events[-1]
    assert final_event["type"] == "final"
    assert "a2ui-container" in final_event["safetyCheckResponse"]
    assert "<a2ui-json>" in final_event["safetyCheckResponse"]
    assert isinstance(final_event["a2uiPayload"], list)
    assert len(final_event["a2uiPayload"]) > 0


def test_rpc_agent_executor_wo004_a2ui_parts():
    """Test prompting for WO004 at Noble Park Substation via RPC/agent executor and assert valid A2UI JSON parts (beginRendering, surfaceUpdate)."""
    import time
    from fastapi.testclient import TestClient
    from app.main import app
    
    client = TestClient(app)
    rpc_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "message/send",
        "params": {
            "message": {
                "messageId": f"test-wo004-{int(time.time())}",
                "role": "user",
                "parts": [{"text": "Generate field safety briefing for WO004 at Noble Park Substation"}]
            }
        }
    }
    response = client.post("/a2a-rpc/", json=rpc_payload)
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    task = data["result"]
    assert task.get("kind") == "task"
    task_id = task["id"]
    
    start_time = time.time()
    while task.get("status", {}).get("state") not in ["completed", "failed", "cancelled"]:
        if time.time() - start_time > 45.0:
            break
        time.sleep(1.0)
        poll_resp = client.post("/a2a-rpc/", json={"jsonrpc": "2.0", "id": 2, "method": "tasks/get", "params": {"id": task_id}})
        if poll_resp.status_code == 200 and "result" in poll_resp.json():
            task = poll_resp.json()["result"]
            
    assert task.get("status", {}).get("state") == "completed", f"Task failed or timed out: {task}"
    
    found_begin_rendering = False
    found_surface_update = False
    
    parts_to_check = []
    for art in task.get("artifacts", []):
        parts_to_check.extend(art.get("parts", []))
    for hist in task.get("history", []):
        parts_to_check.extend(hist.get("parts", []))
        
    for part in parts_to_check:
        part_str = str(part)
        if "beginRendering" in part_str or "createSurface" in part_str:
            found_begin_rendering = True
        if "surfaceUpdate" in part_str or "updateComponents" in part_str:
            found_surface_update = True
            
    assert found_begin_rendering, f"Expected beginRendering or createSurface in A2UI JSON parts, got: {parts_to_check}"
    assert found_surface_update, f"Expected surfaceUpdate or updateComponents in A2UI JSON parts, got: {parts_to_check}"


def test_rpc_agent_executor_assigned_work_orders_single_card():
    from app.main import app
    from fastapi.testclient import TestClient
    import time
    
    client = TestClient(app)
    req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "message/send",
        "params": {
            "message": {
                "messageId": "msg_assigned_wo_test",
                "role": "user",
                "parts": [{"kind": "text", "text": "What are my assigned work orders?"}]
            }
        }
    }
    
    response = client.post("/a2a-rpc/", json=req)
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    task = data["result"]
    assert task.get("kind") == "task"
    task_id = task["id"]
    
    start_time = time.time()
    while task.get("status", {}).get("state") not in ["completed", "failed", "cancelled"]:
        if time.time() - start_time > 45.0:
            break
        time.sleep(1.0)
        poll_resp = client.post("/a2a-rpc/", json={"jsonrpc": "2.0", "id": 2, "method": "tasks/get", "params": {"id": task_id}})
        if poll_resp.status_code == 200 and "result" in poll_resp.json():
            task = poll_resp.json()["result"]
            
    assert task.get("status", {}).get("state") == "completed", f"Task failed or timed out: {task}"
    
    found_begin_rendering = False
    found_surface_update = False
    
    parts_to_check = []
    for art in task.get("artifacts", []):
        parts_to_check.extend(art.get("parts", []))
    for hist in task.get("history", []):
        parts_to_check.extend(hist.get("parts", []))
        
    for part in parts_to_check:
        part_str = str(part)
        if "beginRendering" in part_str or "createSurface" in part_str:
            found_begin_rendering = True
        if "surfaceUpdate" in part_str or "updateComponents" in part_str:
            found_surface_update = True
            
    assert found_begin_rendering, f"Expected beginRendering or createSurface in A2UI JSON parts for assigned work orders, got: {parts_to_check}"
    assert found_surface_update, f"Expected surfaceUpdate or updateComponents in A2UI JSON parts for assigned work orders, got: {parts_to_check}"
