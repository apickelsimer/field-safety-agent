"""
Conversational Safety Supervisor Agent ADK Entrypoint.
Discovered by ADK Playground as `field_safety`.
"""

import os
import sys

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from app.adk_agent import ADKFieldSafetySupervisor, adk_agent, SUPERVISOR_ADK_INSTRUCTION

if adk_agent is not None:
    root_agent = adk_agent
else:
    root_agent = ADKFieldSafetySupervisor(model_name=os.getenv("MODEL_NAME", "gemini-3.6-flash"))

agent = root_agent
app = agent
