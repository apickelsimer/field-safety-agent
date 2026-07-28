"""
Root Google ADK Agent Entrypoint.
Imported by `agents-cli deploy` and `agents-cli publish gemini-enterprise`.
"""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from app.adk_agent import ADKFieldSafetySupervisor, adk_agent, SUPERVISOR_ADK_INSTRUCTION
from app.a2ui_platform import A2UIFieldSafetyAgent, a2ui_adk_agent, A2UI_SUPERVISOR_INSTRUCTION
from app.tools import (
    fetch_location_alerts,
    fetch_weather_forecast,
    fetch_emergency_alerts,
    location_hazards_adk_tool,
    weather_forecast_adk_tool,
    emergency_alerts_adk_tool
)

from app.conversational_agent import root_agent as conversational_root_agent
from app.a2ui_agent import root_agent as a2ui_root_agent

# Export agents
root_agent = conversational_root_agent
conversational_agent = conversational_root_agent
a2ui_agent = a2ui_root_agent

# Toggle default root_agent if AGENT_MODE is set
# Note: When AGENT_MODE="a2ui" or when referencing a2ui_agent, system prompt & generation rules
# strictly mandate that whenever a safety briefing or analysis is requested, the model must emit
# valid A2UI JSON Lines ({"beginRendering":...}, {"surfaceUpdate":...}) rather than plain text placeholders.
agent_mode = os.getenv("AGENT_MODE", "conversational").lower()
if agent_mode == "a2ui":
    root_agent = a2ui_root_agent

agent = root_agent


