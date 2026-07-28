"""
Unit tests for A2UI Agent Executor, callback processing, streaming payload recovery, and interceptors.
"""

import sys
import os
import pytest

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.a2ui_platform import A2UIFieldSafetyAgent, render_field_safety_a2ui, generate_a2ui_webframe_messages
from app.agent_executor import (
    _parse_concatenated_json_values,
    _split_combined_a2ui_data,
    create_progress_surface,
    _replace_proxy_urls,
    _repair_catalog_id,
    _progress_bar_text,
    _public_progress_steps,
    _tool_progress,
)
from app.a2ui_agent import root_agent


def test_a2ui_agent_initialization():
    agent = A2UIFieldSafetyAgent(model_name="gemini-3.6-flash")
    assert agent.name == "field_workforce_safety_a2ui_agent"
    assert agent.model_name == "gemini-3.6-flash"
    assert "A2UI" in agent.instruction


def test_field_safety_a2ui_root_agent():
    assert root_agent.name == "field_workforce_safety_a2ui_agent"
    assert len(root_agent.tools) == 4
    tool_names = [getattr(t, "name", str(t)) for t in root_agent.tools]
    assert "get_field_safety_resources" in str(tool_names)
    assert "fetch_location_alerts" in str(tool_names)
    assert "fetch_weather_forecast" in str(tool_names)
    assert "fetch_emergency_alerts" in str(tool_names)


def test_a2ui_utils_concatenated_json():
    raw = '[{"beginRendering": {"surfaceId": "test1"}}]{"surfaceUpdate": {"surfaceId": "test1"}}'
    values = _parse_concatenated_json_values(raw)
    assert len(values) == 2
    assert isinstance(values[0], list)
    assert isinstance(values[1], dict)
    assert "beginRendering" in values[0][0]
    assert "surfaceUpdate" in values[1]


def test_a2ui_utils_split_combined_data():
    combined = {
        "version": "v0.9",
        "createSurface": {"surfaceId": "test-surface", "catalogId": "basic"},
        "updateComponents": {"surfaceId": "test-surface", "components": []}
    }
    split = _split_combined_a2ui_data(combined)
    assert len(split) == 2
    assert split[0] == {"version": "v0.9", "createSurface": combined["createSurface"]}
    assert split[1] == {"version": "v0.9", "updateComponents": combined["updateComponents"]}


def test_a2ui_utils_progress_surface():
    surface = create_progress_surface("prog-1", "Safety Eval", "Checking", ["Step 1", "Step 2"])
    assert len(surface) == 2
    assert "beginRendering" in surface[0]
    assert "surfaceUpdate" in surface[1]
    assert surface[0]["beginRendering"]["surfaceId"] == "prog-1"


def test_replace_proxy_urls(monkeypatch):
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "TEST_KEY_123")
    data = {
        "mapUrl": "/maps/embed?mode=place&q=Melbourne+VIC",
        "nested": ["/maps/embed?mode=directions&origin=A&destination=B"],
        "normal": "https://example.com"
    }
    replaced = _replace_proxy_urls(data)
    assert "https://www.google.com/maps/embed/v1/place?key=TEST_KEY_123&q=Melbourne+VIC" in replaced["mapUrl"]
    assert "https://www.google.com/maps/embed/v1/directions?key=TEST_KEY_123&origin=A&destination=B" in replaced["nested"][0]
    assert replaced["normal"] == "https://example.com"


def test_repair_catalog_id():
    msg = {"createSurface": {"surfaceId": "s1", "catalogId": "hallucinated_agent:v1"}}
    _repair_catalog_id(msg, "valid_catalog_123")
    assert msg["createSurface"]["catalogId"] == "valid_catalog_123"


def test_progress_bar_text():
    assert "██████████░░░░░░░░░░  50%" in _progress_bar_text(50)
    assert "▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░  50%" in _progress_bar_text(50, failed=True)


def test_public_progress_steps():
    steps = [
        {
            "title": "Analyzing Hazards",
            "tools": [
                {"name": "fetch_location_alerts", "state": "done"},
                {"name": "fetch_weather_forecast", "state": "running"}
            ]
        }
    ]
    done, total, pct = _tool_progress(steps)
    assert done == 1 and total == 2 and pct == 50
    
    pub = _public_progress_steps(steps)
    assert len(pub) == 1
    assert pub[0]["completedTools"] == 1
    assert pub[0]["totalTools"] == 2
    assert pub[0]["tools"][0]["label"] == "fetch location alerts"
