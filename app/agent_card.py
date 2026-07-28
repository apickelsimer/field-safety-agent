"""RFC 8615 compliant AgentCard definition for GCP Field Workforce Safety Agent."""

import os
from typing import List
from a2a.types import AgentCapabilities, AgentCard, AgentSkill
from a2ui.a2a.extension import get_a2ui_agent_extension
from a2ui.schema.constants import VERSION_0_8


def build_field_safety_agent_card(base_url: str = None) -> AgentCard:
    """Builds and returns the RFC 8615 compliant AgentCard for Field Safety."""
    if not base_url or base_url == "http://localhost:8080":
        base_url = os.environ.get("AGENT_URL") or os.environ.get("APP_URL") or base_url or "http://localhost:8080"
    if base_url.startswith("http://") and "localhost" not in base_url and "127.0.0.1" not in base_url:
        base_url = "https://" + base_url[7:]
    base_url = base_url.rstrip("/")
    # Advertise strictly A2UI v0.8 for full compatibility with Gemini Enterprise App
    extensions = [
        get_a2ui_agent_extension(
            version=VERSION_0_8,
            accepts_inline_catalogs=True,
            supported_catalog_ids=["field_safety_catalog_v0_8", "https://a2ui.org/specification/v0_8/basic_catalog.json"],
        ),
    ]

    capabilities = AgentCapabilities(
        streaming=True,
        extensions=extensions,
    )

    skills = [
        AgentSkill(
            id="field_safety_briefing",
            name="Field Safety Briefing",
            description="Generate comprehensive safety briefings and PPE hazard assessments for field work orders.",
            tags=["safety", "workorder", "hazard", "ppe"],
            examples=[
                "Generate a field safety briefing for work order WO001 at Dandenong Substation.",
                "Perform a safety check for work order WO002 at Richmond Terminal Station.",
                "EMERGENCY PRIORITY: Perform immediate safety assessment for WO004 at Noble Park Substation.",
            ],
        ),
        AgentSkill(
            id="vicemergency_hazard_check",
            name="VicEmergency Hazard Check",
            description="Check real-time emergency incidents and weather conditions around field infrastructure.",
            tags=["emergency", "weather", "vicemergency", "alerts"],
            examples=[
                "Check weather and site hazards for work order WO005 at Ballarat Substation.",
                "Assess high voltage feeder maintenance safety for WO006 in Bendigo.",
            ],
        ),
    ]

    rpc_url = base_url if base_url.endswith("/a2a-rpc") else f"{base_url}/a2a-rpc"
    icon_url = f"{base_url}/agent-icon.png"
    return AgentCard(
        name="Field Safety",
        description="Field Safety AI Agent that assists with work orders, safety briefings, weather, location and PPE requirements.",
        url=rpc_url,
        icon_url=icon_url,
        version="1.0.0",
        default_input_modes=["text/plain", "application/json"],
        default_output_modes=["text/plain", "application/json", "application/json+a2ui"],
        capabilities=capabilities,
        skills=skills,
    )
