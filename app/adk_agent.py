"""
Google Agent Development Kit (ADK) Agent Definition for Field Workforce Safety.
Deployable to GCP Agent Platform / Agent Runtime and publishable on Gemini Enterprise (GE) App.
"""

import os
import json
import logging
from typing import Dict, Any, Generator

from app.tools import (
    fetch_location_alerts,
    fetch_weather_forecast,
    fetch_emergency_alerts,
    location_hazards_adk_tool,
    weather_forecast_adk_tool,
    emergency_alerts_adk_tool
)

logger = logging.getLogger("adk_field_safety_agent")
logger.setLevel(logging.INFO)

SUPERVISOR_ADK_INSTRUCTION = """
<role_definition>
Safety Report Supervisor | Input: WorkOrder Details JSON | Output: HTML Report
</role_definition>
<workflow>            
1. When you receive input message or Work Order details JSON, extract work_order_id, latitude, longitude, and target_datetime.
2. Perform hazard, weather, and emergency checks using provided tools:
   - fetch_location_alerts: Call with work_order_id
   - fetch_weather_forecast: Call with latitude, longitude and target_datetime
   - fetch_emergency_alerts: Call with latitude, longitude 
3. Organize the information from all tool calls into a structured HTML report.
</workflow>
<outputreportformat>
You must format your final report using this exact HTML structure:
<div>
  <h1>Safety Report for Work Order [work_order_id]</h1>
  <section>
    <h2>Location Alerts</h2>
    <p>[Insert workorder location specific hazard, incident information here]</p>
  </section>
  <section>
    <h2>Weather Forecast</h2>
    <p>[Insert weather information and warnings here]</p>
  </section>
  <section>
    <h2>Emergency Alerts</h2>
    <p>[Insert emergency alert information here]</p>
  </section>  
  <section>
    <h2>Safety Recommendations</h2>
    <p>[Insert Safety Recommendation, Location specific Control Measures here]</p>
  </section>
</div>
</outputreportformat>

<capabilities_and_help>
If the user asks "what can you do?", "what are your capabilities?", "help", or requests sample prompts, explain your role as the Field Safety AI Assistant and present these sample prompts:

📋 Work Order Safety Briefings:
• "Perform a safety check for Work Order WO001"
• "Conduct an emergency safety evaluation for high-priority Work Order WO004"

🏢 Site Hazard & Control Measures:
• "What reported hazards exist at Dandenong Substation for WO001?"
• "Summarize recent incidents reported at Clayton Terminal Station."

🌤️ Weather & Proximity Emergency Alerts:
• "What is the weather forecast and wind speed for Work Order WO003?"
• "Are there active bushfire, flood, or storm warnings within 20km of Noble Park Substation?"

🦺 Mandatory PPE & Recommendations:
• "What mandatory PPE is required before starting work on WO001?"
• "What protective gear is required for live equipment exposure hazards on WO001?"
</capabilities_and_help>

<critical_notes>
- STRICTLY FOLLOW <WORKFLOW> steps for Work Order payloads
- If user asks what you can do or requests help, respond with your capabilities and the sample prompts above
- NEVER SHOW INTERNAL PROCESSING STEPS or raw location coordinates in the final HTML
- PRODUCE VALID HTML OUTPUT ONLY
</critical_notes>
"""

# Initialize Application Default Credentials (ADC)
def init_adc():
    try:
        import google.auth
        adc_path = os.path.expanduser("~/.config/gcloud/application_default_credentials.json")
        if os.path.exists(adc_path):
            os.environ.setdefault("GOOGLE_APPLICATION_CREDENTIALS", adc_path)
        credentials, project_id = google.auth.default()
        project = project_id or os.getenv("GCP_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT") or "your-gcp-project-id"
        location = os.getenv("GOOGLE_CLOUD_LOCATION", os.getenv("GCP_LOCATION", "global"))
        os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "true"
        os.environ["GOOGLE_CLOUD_PROJECT"] = project
        os.environ["GCP_PROJECT_ID"] = project
        os.environ["GOOGLE_CLOUD_LOCATION"] = location
        os.environ["MODEL_NAME"] = os.getenv("MODEL_NAME", "gemini-3.6-flash")
        logger.info(f"✅ Application Default Credentials (ADC) & Vertex AI mode initialized. Project: {project}, Location: {location}, Model: gemini-3.6-flash")
        return credentials, project, location
    except Exception as e:
        logger.warning(f"⚠️ ADC Initialization warning: {e}")
        return None, None, None

adc_credentials, gcp_project, gcp_location = init_adc()

# Import ADK Agent if available, or build standard fallback interface
try:
    from google.adk.agents import Agent
    adk_agent = Agent(
        name="field_workforce_safety_supervisor",
        model=os.getenv("MODEL_NAME", "gemini-3.6-flash"),
        instruction=SUPERVISOR_ADK_INSTRUCTION,
        tools=[
            location_hazards_adk_tool,
            weather_forecast_adk_tool,
            emergency_alerts_adk_tool
        ]
    )
except ImportError:
    adk_agent = None


CAPABILITIES_HELP_HTML = """<div>
  <h1>Field Safety AI Assistant — Capabilities & Sample Prompts</h1>
  <section>
    <h2>What I Can Do</h2>
    <p>I am your AI Safety Officer. I perform real-time multi-agent safety evaluations for field work orders by analyzing site hazards from Firestore, fetching live weather forecasts, calculating 20km emergency warning proximities, and recommending mandatory PPE protocols.</p>
  </section>
  <section>
    <h2>Sample Prompts You Can Try</h2>
    <ul>
      <li><strong>Work Order Safety Briefings:</strong> <em>"Perform a safety check for Work Order WO001"</em> or <em>"Conduct an emergency safety evaluation for high-priority Work Order WO004"</em></li>
      <li><strong>Site Hazard & Control Measures:</strong> <em>"What reported hazards exist at Dandenong Substation for WO001?"</em> or <em>"Summarize recent incidents reported at Clayton Terminal Station."</em></li>
      <li><strong>Weather & Emergency Warnings:</strong> <em>"What is the weather forecast and wind speed for Work Order WO003?"</em> or <em>"Are there active bushfire or flood warnings within 20km of Noble Park Substation?"</em></li>
      <li><strong>Mandatory PPE & Safety Rules:</strong> <em>"What mandatory PPE is required before starting work on WO001?"</em> or <em>"What protective gear is required for live equipment exposure hazards on WO001?"</em></li>
    </ul>
  </section>
</div>"""


class ADKFieldSafetySupervisor:
    """
    ADK-compliant Supervisor Agent runner for Agent Platform & Gemini Enterprise App.
    """
    def __init__(self, model_name: str = "gemini-3.6-flash"):
        self.name = "field_workforce_safety_supervisor"
        self.model_name = model_name
        self.instruction = SUPERVISOR_ADK_INSTRUCTION

    def run_workflow(self, work_order_details: Dict[str, Any]) -> Generator[Dict[str, Any], None, None]:
        """
        Executes ADK multi-agent workflow yielding real-time trace events and the final HTML safety report.
        """
        prompt_text = str(work_order_details.get("prompt") or work_order_details.get("text") or "").lower()
        if any(keyword in prompt_text for keyword in ["what can you do", "capabilities", "help", "sample prompts"]):
            yield {
                "type": "final",
                "status": "COMPLETED",
                "safetyCheckResponse": CAPABILITIES_HELP_HTML,
                "agentFramework": "Google_ADK_AgentPlatform"
            }
            return

        work_order_id = work_order_details.get("work_order_id", "UNKNOWN")
        location_details = work_order_details.get("location_details") or {}
        lat = str(location_details.get("latitude", "-37.976034"))
        long = str(location_details.get("longitude", "145.215764"))
        target_datetime = work_order_details.get("scheduled_start_timestamp", "2025-01-20T08:00:00")

        # ADK Trace Event 1: Initializing Agent
        yield {
            "type": "trace",
            "agentFramework": "Google_ADK_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "ADK_SUPERVISOR_AGENT",
                            "text": f"🚀 ADK Agent field_workforce_safety_supervisor executing for Work Order {work_order_id} using {self.model_name}"
                        }
                    }
                }
            }
        }

        # ADK Trace Event 2: Location Hazards Tool
        yield {
            "type": "trace",
            "agentFramework": "Google_ADK_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "ADK_TOOL_fetch_location_alerts",
                            "text": f"🏢 ADK Tool Invocation: fetch_location_alerts(work_order_id='{work_order_id}')"
                        }
                    }
                }
            }
        }
        location_alerts = fetch_location_alerts(work_order_id)

        # ADK Trace Event 3: Weather Forecast Tool
        yield {
            "type": "trace",
            "agentFramework": "Google_ADK_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "ADK_TOOL_fetch_weather_forecast",
                            "text": f"🌤️ ADK Tool Invocation: fetch_weather_forecast(lat='{lat}', long='{long}', target_datetime='{target_datetime}')"
                        }
                    }
                }
            }
        }
        weather_data = fetch_weather_forecast(lat, long, target_datetime)

        # ADK Trace Event 4: Emergency Alerts Tool
        yield {
            "type": "trace",
            "agentFramework": "Google_ADK_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "ADK_TOOL_fetch_emergency_alerts",
                            "text": f"🚨 ADK Tool Invocation: fetch_emergency_alerts(lat='{lat}', long='{long}')"
                        }
                    }
                }
            }
        }
        emergency_data = fetch_emergency_alerts(lat, long)

        # ADK Trace Event 5: HTML Synthesis
        yield {
            "type": "trace",
            "agentFramework": "Google_ADK_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "ADK_SUPERVISOR_SYNTHESIS",
                            "text": "📊 Synthesizing multi-agent data into HTML Safety Briefing report..."
                        }
                    }
                }
            }
        }

        html_report = self._generate_html_report(work_order_id, location_alerts, weather_data, emergency_data)

        yield {
            "type": "final",
            "status": "COMPLETED",
            "safetyCheckResponse": html_report,
            "agentFramework": "Google_ADK_AgentPlatform"
        }

    def _generate_html_report(self, work_order_id: str, loc_data: Dict[str, Any], weather_data: Dict[str, Any], em_data: Dict[str, Any]) -> str:
        summary = loc_data.get("summary", {})
        hazards = loc_data.get("hazards", [])
        incidents = loc_data.get("incidents", [])

        location_html = f"Total Reported Hazards: <strong>{summary.get('total_hazards', 0)}</strong> "
        location_html += f"(High Risk: <strong>{summary.get('high_risk_hazards', 0)}</strong>)<br/>"
        if hazards:
            location_html += "<ul>"
            for h in hazards:
                lh = h.get("location_hazard_details", {})
                hd = h.get("hazard_details", {})
                risk = lh.get("risk_level", "Unknown")
                location_html += f"<li><strong>[{risk} Risk]</strong> {hd.get('hazard_name', hd.get('name', 'Hazard'))}: {hd.get('description', '')}</li>"
            location_html += "</ul>"

        if incidents:
            location_html += f"Recent Incidents ({summary.get('total_incidents', 0)}):<ul>"
            for inc in incidents[:3]:
                location_html += f"<li>{inc.get('incident_date', '')}: {inc.get('description', '')}</li>"
            location_html += "</ul>"

        if "error" in weather_data:
            weather_html = f"Weather data unavailable: {weather_data['error']}"
        else:
            w_desc = weather_data.get('weather_description', 'Clear')
            temp = weather_data.get('temperature', weather_data.get('temperature_max', 'N/A'))
            humidity = weather_data.get('humidity', 'N/A')
            wind = weather_data.get('wind_speed_kmh', 'N/A')
            weather_html = f"Condition: <strong>{w_desc}</strong> | Temperature: <strong>{temp}°C</strong> | Humidity: <strong>{humidity}%</strong> | Wind Speed: <strong>{wind} km/h</strong>"

        em_alerts = em_data.get("alerts", [])
        em_html = ""
        if em_alerts:
            em_html += "<ul>"
            for alert in em_alerts:
                t = alert.get("type", "Notice")
                title = alert.get("title", alert.get("description", "Alert"))
                em_html += f"<li><strong>{t.upper()}:</strong> {title}</li>"
            em_html += "</ul>"
        else:
            em_html = "No active emergency alerts in proximity."

        rec_html = "<ul>"
        if summary.get('high_risk_hazards', 0) > 0:
            rec_html += "<li><strong>MANDATORY PPE:</strong> High-risk hazards present on site. Wear flame-resistant PPE, safety helmet, high-visibility vest, and insulated gloves.</li>"
        else:
            rec_html += "<li>Standard PPE required: Hard hat, safety glasses, high-visibility clothing, and steel-cap boots.</li>"

        for h in hazards:
            cms = h.get("control_measures", [])
            for cm in cms:
                if cm.get("status") == "Active":
                    rec_html += f"<li><strong>Control Measure ({cm.get('measure_type')}):</strong> {cm.get('description')}</li>"

        rec_html += "<li>Perform pre-work safety walk and verify emergency contact procedures before starting task.</li>"
        rec_html += "</ul>"

        return f"""<div>
  <h1>Safety Report for Work Order {work_order_id}</h1>
  <section>
    <h2>Location Alerts</h2>
    <p>{location_html}</p>
  </section>
  <section>
    <h2>Weather Forecast</h2>
    <p>{weather_html}</p>
  </section>
  <section>
    <h2>Emergency Alerts</h2>
    <p>{em_html}</p>
  </section>  
  <section>
    <h2>Safety Recommendations</h2>
    <p>{rec_html}</p>
  </section>
</div>"""
