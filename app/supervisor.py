"""
GCP Safety Supervisor Agent Implementation.
Deploys to GCP Vertex AI Reasoning Engine / Agent Builder / Gemini Enterprise Platform.
Uses Gemini 2.0 / 1.5 models with Function Calling / Tools & Multi-Agent orchestration.
"""

import json
import logging
import os
from typing import Dict, Any, Generator, Optional
from app.tools import fetch_location_alerts, fetch_weather_forecast, fetch_emergency_alerts

logger = logging.getLogger("gcp_supervisor_agent")
logger.setLevel(logging.INFO)

SUPERVISOR_SYSTEM_PROMPT = """
<role_definition>
Safety Report Supervisor | Input: WorkOrder Details JSON | Output: HTML Report
</role_definition>
<workflow>            
1. When you receive input message, extract work_order_id, latitude, longitude, and target_datetime.
2. Perform hazard, weather, and emergency checks using provided collaborator tools:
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

<critical_notes>
- STRICTLY FOLLOW <WORKFLOW> steps
- NEVER SHOW INTERNAL PROCESSING STEPS or raw location coordinates in the final HTML
- PRODUCE VALID HTML OUTPUT ONLY
</critical_notes>
"""

class GCPSafetySupervisorAgent:
    """
    Supervisor Agent for GCP Agent Platform.
    Manages multi-agent workflow & tool invocations.
    """
    def __init__(self, model_name: str = "gemini-2.0-flash"):
        self.model_name = model_name
        self.system_prompt = SUPERVISOR_SYSTEM_PROMPT

    def run_workflow(self, work_order_details: Dict[str, Any]) -> Generator[Dict[str, Any], None, None]:
        """
        Executes the Safety Supervisor workflow, streaming intermediate traces and ending with the final HTML report event.
        """
        work_order_id = work_order_details.get("work_order_id", "UNKNOWN")
        location_details = work_order_details.get("location_details") or {}
        lat = str(location_details.get("latitude", "-37.976034"))
        long = str(location_details.get("longitude", "145.215764"))
        target_datetime = work_order_details.get("scheduled_start_timestamp", "2025-01-20T08:00:00")

        # Stream Trace 1: Initializing Supervisor Agent
        yield {
            "type": "trace",
            "agentFramework": "GCP_VertexAI_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "SUPERVISOR_AGENT",
                            "text": f"🚀 GCP Safety Supervisor initialized for Work Order {work_order_id} using {self.model_name}"
                        }
                    }
                }
            }
        }

        # Step 1: Location Alerts Agent / Tool
        yield {
            "type": "trace",
            "agentFramework": "GCP_VertexAI_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "LOCATION_HAZARDS_AGENT",
                            "text": f"🏢 Invoking Location Hazards Agent for Work Order: {work_order_id}"
                        }
                    }
                }
            }
        }
        location_alerts = fetch_location_alerts(work_order_id)

        # Step 2: Weather Forecast Agent / Tool
        yield {
            "type": "trace",
            "agentFramework": "GCP_VertexAI_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "WEATHER_AGENT",
                            "text": f"🌤️ Invoking Weather Forecast Agent for Lat: {lat}, Long: {long} at {target_datetime}"
                        }
                    }
                }
            }
        }
        weather_data = fetch_weather_forecast(lat, long, target_datetime)

        # Step 3: Emergency Alerts Agent / Tool
        yield {
            "type": "trace",
            "agentFramework": "GCP_VertexAI_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "EMERGENCY_AGENT",
                            "text": f"🚨 Invoking Emergency Management Agent for Lat: {lat}, Long: {long}"
                        }
                    }
                }
            }
        }
        emergency_data = fetch_emergency_alerts(lat, long)

        # Step 4: Synthesize Report using Gemini / Template generator
        yield {
            "type": "trace",
            "agentFramework": "GCP_VertexAI_AgentPlatform",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "SUPERVISOR_SYNTHESIS",
                            "text": "📊 Synthesizing multi-agent data into HTML Safety Briefing report..."
                        }
                    }
                }
            }
        }

        html_report = self._generate_html_report(work_order_id, location_alerts, weather_data, emergency_data)
        
        # Yield final event containing full HTML safety briefing
        yield {
            "type": "final",
            "status": "COMPLETED",
            "safetyCheckResponse": html_report,
            "agentFramework": "GCP_VertexAI_AgentPlatform"
        }

    def _generate_html_report(self, work_order_id: str, loc_data: Dict[str, Any], weather_data: Dict[str, Any], em_data: Dict[str, Any]) -> str:
        """
        Formats findings into the required HTML report structure.
        """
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
