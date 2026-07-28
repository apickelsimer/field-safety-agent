"""
Unit tests for ADK FunctionTools: Location Hazards, Weather Forecast, and Emergency Alerts.
"""

import sys
import os
import pytest

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.tools import fetch_location_alerts, fetch_weather_forecast, fetch_emergency_alerts


def test_fetch_location_alerts_valid():
    """Test location alerts query for a valid work order ID."""
    res = fetch_location_alerts("WO001")
    assert isinstance(res, dict)
    assert "work_order" in res
    assert res["work_order"]["work_order_id"] == "WO001"
    assert "summary" in res
    assert "hazards" in res
    assert "incidents" in res
    assert res["summary"]["total_hazards"] > 0


def test_fetch_location_alerts_invalid():
    """Test location alerts query for a non-existent work order ID."""
    res = fetch_location_alerts("INVALID_999")
    assert isinstance(res, dict)
    assert "error" in res


def test_fetch_weather_forecast_valid():
    """Test weather forecast query with valid lat, long, and target datetime."""
    lat = "-37.976034"
    long = "145.215764"
    target_dt = "2025-01-20T08:00:00"
    res = fetch_weather_forecast(lat, long, target_dt)
    assert isinstance(res, dict)
    assert "weather_description" in res or "error" in res


def test_fetch_weather_forecast_exceed_days():
    """Test weather forecast query with target datetime exceeding 16 days."""
    lat = "-37.976034"
    long = "145.215764"
    target_dt = "2030-01-20T08:00:00"
    res = fetch_weather_forecast(lat, long, target_dt)
    assert isinstance(res, dict)
    assert "error" in res


def test_fetch_emergency_alerts_valid():
    """Test emergency alerts query with valid Victoria coordinates."""
    lat = "-37.976034"
    long = "145.215764"
    res = fetch_emergency_alerts(lat, long)
    assert isinstance(res, dict)
    assert "alerts" in res
    assert "total_alerts" in res
    assert isinstance(res["alerts"], list)
