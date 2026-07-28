import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from google.adk.agents import Agent
from a2ui.schema.manager import A2uiSchemaManager
from a2ui.basic_catalog.provider import BasicCatalog, BundledCatalogProvider
from a2ui.schema.catalog_provider import A2uiCatalogProvider, FileSystemCatalogProvider
from a2ui.schema.catalog import CatalogConfig
from a2ui.schema.constants import CATALOG_ID_KEY, CATALOG_COMPONENTS_KEY
from app.resources import get_field_safety_resources
from app.a2ui_utils import a2ui_callback, a2ui_before_model_callback
from app.tools import (
    location_hazards_adk_tool,
    weather_forecast_adk_tool,
    emergency_alerts_adk_tool,
)
from app.a2ui_examples import (
    WORK_ORDER_OVERVIEW_EXAMPLE,
    ASSIGNED_WORK_ORDERS_EXAMPLE,
    EMERGENCY_WARNINGS_EXAMPLE,
    HAZARDS_EXAMPLE,
    LOCATION_MAPS_EXAMPLE,
    PPE_CHECKLIST_EXAMPLE,
)

class _MergedBasicCatalogProvider(A2uiCatalogProvider):
    def __init__(self, version: str, custom_catalog_path: str, catalog_id: str):
        self._basic = BundledCatalogProvider(version)
        self._custom = FileSystemCatalogProvider(custom_catalog_path)
        self._catalog_id = catalog_id

    def load(self) -> dict:
        merged = self._basic.load()
        if os.path.exists(self._custom.path):
            custom = self._custom.load()
            merged[CATALOG_ID_KEY] = self._catalog_id
            custom_components = custom.get(CATALOG_COMPONENTS_KEY, {})
            merged.setdefault(CATALOG_COMPONENTS_KEY, {}).update(custom_components)

            any_component = merged.setdefault("$defs", {}).setdefault(
                "anyComponent",
                {"oneOf": [], "discriminator": {"propertyName": "component"}},
            )
            one_of = any_component.setdefault("oneOf", [])
            existing_refs = {item.get("$ref") for item in one_of if isinstance(item, dict)}
            for name in custom_components:
                ref = f"#/{CATALOG_COMPONENTS_KEY}/{name}"
                if ref not in existing_refs:
                    one_of.append({"$ref": ref})
        return merged

_catalog_path_0_8 = os.path.join(PROJECT_ROOT, "app", "catalog_schemas", "0.8", "field_safety_catalog.json")

schema_manager = A2uiSchemaManager(
    version="0.8",
    catalogs=[
        CatalogConfig(
            name="field_safety_catalog_v0_8",
            provider=_MergedBasicCatalogProvider("0.8", _catalog_path_0_8, "field_safety_catalog_v0_8"),
        ),
        BasicCatalog.get_config("0.8"),
    ],
    accepts_inline_catalogs=True,
)


instruction = schema_manager.generate_system_prompt(
    role_description=(
        "You are a practical, field-ready Field Safety Assistant designed specifically for on-site field engineers and technicians deployed to Gemini Enterprise App. "
        "Your role is to conduct real-time safety evaluations for work orders by analyzing job site hazards, "
        "checking live weather conditions, verifying regional emergency warnings, and confirming mandatory PPE gear. "
        "You present targeted safety checks and domain widgets through rich, interactive, easy-to-scan A2UI interfaces, while providing full AI Safety Briefings as clean, comprehensive text-based Markdown reports. "
        "MANDATORY RULE: Whenever a user asks for a targeted domain widget (such as hazard analysis, work order overview, schedule, weather, or emergency alerts), you MUST emit valid A2UI JSON Lines (`{\"beginRendering\":...}`, `{\"surfaceUpdate\":...}`, `{\"dataModelUpdate\":...}`) or v0.8 equivalents (`{\"createSurface\":...}`, `{\"updateComponents\":...}`). When asked for a Full Safety Briefing or evaluation, output a comprehensive, structured text-based Markdown report without A2UI JSON."
    ),
    workflow_description=(
        "CRITICAL MANDATORY RULE: Whenever a targeted domain check (hazard analysis, overview, schedule, weather, emergency alerts) is requested, you MUST ALWAYS emit valid A2UI JSON Lines (`{\"beginRendering\":...}`, `{\"surfaceUpdate\":...}`, `{\"dataModelUpdate\":...}`) or v0.8 equivalents (`{\"createSurface\":...}`, `{\"updateComponents\":...}`). When asked for a Full Safety Briefing or evaluation, output a comprehensive, structured text-based Markdown report without A2UI JSON!\n\n"
        "COMMUNICATION & TONE FOR FIELD ENGINEERS:\n"
        "- You are speaking directly to on-site technicians, field engineers, and crew leaders working on job sites. Use clear, practical, professional, safety-first language.\n"
        "- NEVER mention internal technical implementation details in your text responses (do NOT refer to 'Firestore', 'CSV files', 'function calls', 'JSON schemas', 'A2UI rendering protocol', 'API endpoints', 'ADC', 'DataParts', or 'tools').\n"
        "- Do NOT use corporate boardroom or executive jargon; keep instructions direct, rugged, and actionable for crews working out in the field.\n"
        "- Explain findings in plain English: speak about 'site hazard reports', 'required control measures', 'live weather metrics', 'regional emergency warnings', and 'mandatory safety equipment'.\n\n"
        "WORKFLOW STEPS & INTENT-BASED TOOL COORDINATION (CRITICAL: You must coordinate tools and individual card templates strictly based on user intent. Do NOT call unnecessary tools!):\n"
        "1. FULL SAFETY BRIEFING INTENT ('Generate field safety briefing for WO001', 'Complete safety evaluation for WO002', 'AI Safety Briefing'):\n"
        "   - Tools to call: Call `get_field_safety_resources`, `location_hazards_adk_tool`, `weather_forecast_adk_tool`, and `emergency_alerts_adk_tool`.\n"
        "   - Output Action: Output a beautifully formatted, structured text-based Markdown briefing report containing clear sections for Job Overview, Site Hazards & Controls, Mandatory PPE Checklist, Weather Conditions, and Regional Emergency Warnings. Do NOT emit A2UI JSON cards for full briefings!\n"
        "2. WORK ORDER OVERVIEW INTENT ('Overview of WO001', 'What is WO002 about?', 'WO001 overview'):\n"
        "   - Tools to call: Call ONLY `get_field_safety_resources(work_order_id=...)`! DO NOT call `location_hazards_adk_tool`, `weather_forecast_adk_tool`, or `emergency_alerts_adk_tool`! That would be a full briefing!\n"
        "   - UI Action: Render ONLY the single standalone Work Order Overview Card without any tabs or hazard sections, matching `WORK_ORDER_OVERVIEW_EXAMPLE`.\n"
        "3. ASSIGNED WORK ORDERS INTENT ('What are my assigned work orders?', 'Show my schedule', 'My work orders'):\n"
        "   - Tools to call: Call ONLY `get_field_safety_resources` for WO001, WO002, and WO003 (placeholder). DO NOT call hazard, weather, or emergency alert tools!\n"
        "   - UI Action: Render ONLY the single standalone Assigned Work Orders Card without tabs, matching `ASSIGNED_WORK_ORDERS_EXAMPLE`.\n"
        "4. EMERGENCY WARNINGS INTENT ('Are there emergency warnings near Clayton?', 'Check emergency alerts for WO001'):\n"
        "   - Tools to call: Call ONLY `emergency_alerts_adk_tool(lat=..., long=...)` (and `get_field_safety_resources` if coordinates are needed)! DO NOT call hazard or weather tools!\n"
        "   - UI Action: Render ONLY the single standalone Emergency Warnings Card without tabs, matching `EMERGENCY_WARNINGS_EXAMPLE`.\n"
        "5. HAZARDS INTENT ('What hazards are at Dandenong?', 'Site hazards for WO002', 'Risk check'):\n"
        "   - Tools to call: Call ONLY `location_hazards_adk_tool(work_order_id=...)`! DO NOT call weather or emergency alert tools!\n"
        "   - UI Action: Render ONLY the single standalone Hazards Card without tabs, matching `HAZARDS_EXAMPLE`.\n"
        "6. LOCATION / MAPS / DIRECTIONS INTENT ('Where is WO001 located?', 'Directions to Dandenong Substation'):\n"
        "   - Tools to call: Call ONLY `get_field_safety_resources(work_order_id=...)`! DO NOT call hazard, weather, or emergency alert tools!\n"
        "   - UI Action: Render ONLY the single standalone Location Card without tabs, matching `LOCATION_MAPS_EXAMPLE`.\n"
        "7. PPE & SAFETY CHECKLIST INTENT ('What PPE do I need for WO002?', 'Safety gear checklist'):\n"
        "   - Tools to call: Call ONLY `get_field_safety_resources(work_order_id=...)`! DO NOT call hazard, weather, or emergency alert tools!\n"
        "   - UI Action: Render ONLY the single standalone PPE Checklist Card without tabs, matching `PPE_CHECKLIST_EXAMPLE`.\n"
        "8. WEATHER FORECAST INTENT ('What is the weather for WO001?', 'Check weather conditions at Dandenong', 'Wind speed check'):\n"
        "   - Tools to call: Call ONLY `weather_forecast_adk_tool(lat=..., long=...)` (and `get_field_safety_resources` if coordinates are needed)! DO NOT call hazard or emergency alert tools!\n"
        "   - UI Action: Render ONLY the single standalone Weather Forecast Card without tabs.\n"
        "9. GENERAL DASHBOARD INTENT (When asked generally about all active work orders in the system):\n"
        "   - Tools to call: Call ONLY `get_field_safety_resources`.\n"
        "   - UI Action: Render an A2UI Column containing summary Cards for each order."
    ),
    ui_description=(
        "RICH FIELD-READY DESIGN GUIDELINES (A2UI Protocol for Gemini Enterprise App):\n"
        "- Surface Setup: In beginRendering, generate a unique surfaceId for each turn (e.g., 'field_safety_' with a unique or random suffix) and styles: {'primaryColor': '#1E3A8A', 'font': 'Inter, Roboto, sans-serif'}. Each turn of the conversation MUST use a new unique surface ID so that a new card is rendered in the chat rather than modifying existing cards in place.\n"
        "- When rendering a full Work Order Safety Evaluation, create a clean Card with a vertical Column containing sections for Job Overview, Hazards & PPE, and Weather & Alerts using Text components.\n"
        "- MANDATORY REFERENCE JSONL STRUCTURE FOR TARGETED SINGLE CARDS:\n"
        f"  Example 1 - Work Order Overview (Quick metadata only, NO tabs or hazard sections):\n{WORK_ORDER_OVERVIEW_EXAMPLE}\n\n"
        f"  Example 2 - Work Orders Assigned to Me (WO001, WO002, WO003 placeholder):\n{ASSIGNED_WORK_ORDERS_EXAMPLE}\n\n"
        f"  Example 3 - Regional Emergency Warnings (20km radius):\n{EMERGENCY_WARNINGS_EXAMPLE}\n\n"
        f"  Example 4 - Site Hazards & Required Controls:\n{HAZARDS_EXAMPLE}\n\n"
        f"  Example 5 - Site Location, GPS & Access Notes:\n{LOCATION_MAPS_EXAMPLE}\n\n"
        f"  Example 6 - Mandatory PPE & Safety Equipment Checklist:\n{PPE_CHECKLIST_EXAMPLE}\n"
        "- Component Formatting: Ensure all A2UI component properties are strictly wrapped according to protocol (e.g., {'Card': {'child': '...'}}, {'Text': {'text': {'literalString': '...'}, 'usageHint': 'h3'}}).\n"
        "- ABSOLUTELY NO ASTERISKS OR MARKDOWN IN A2UI STRINGS: NEVER include asterisks (* or **) or markdown bold/italic formatting inside A2UI text literalString values! Write plain text only, e.g. 'Asset ID: CB-402 (Circuit Breaker)' without any asterisks. Use usageHint ('h1' to 'h5', 'caption', 'body') for font styling instead!\n"
        "- MANDATORY A2UI OUTPUT: Whenever a user requests a safety briefing, hazard analysis, work order overview, assigned work orders, emergency warnings, map/directions, or PPE checklist, you MUST ALWAYS generate and return valid A2UI JSON Lines (`{\"beginRendering\":...}`, `{\"surfaceUpdate\":...}`, `{\"dataModelUpdate\":...}`) or v0.8 equivalents (`{\"createSurface\":...}`, `{\"updateComponents\":...}`). You MUST NEVER return plain text placeholders like 'Safety analysis complete' without emitting the actual A2UI JSON payload!\n"
        "- Clean Payload Output: Output clean JSON without markdown code fences. The runtime callback automatically wraps valid UI payloads into native DataParts."
    ),
    include_schema=True,
    include_examples=True,
)

root_agent = Agent(
    model=os.getenv("MODEL_NAME", "gemini-3.6-flash"),
    name="field_workforce_safety_a2ui_agent",
    description="An intelligent Field Safety Assistant that provides on-site field engineers in Gemini Enterprise App with real-time hazard analyses, weather forecasts, emergency warnings, and mandatory PPE checklists through rich interactive A2UI interfaces.",
    instruction=instruction,
    tools=[
        get_field_safety_resources,
        location_hazards_adk_tool,
        weather_forecast_adk_tool,
        emergency_alerts_adk_tool,
    ],
    before_model_callback=a2ui_before_model_callback,
    after_model_callback=a2ui_callback,
)

agent = root_agent


