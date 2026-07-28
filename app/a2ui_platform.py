import os
import json
import logging
from typing import Dict, Any, Generator

logger = logging.getLogger("a2ui_field_safety_agent")
logger.setLevel(logging.INFO)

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
        logger.info(f"✅ Application Default Credentials (ADC) & Vertex AI mode initialized for A2UI Agent. Project: {project}, Location: {location}")
        return credentials, project, location
    except Exception as e:
        logger.warning(f"⚠️ ADC Initialization warning: {e}")
        return None, None, None

adc_credentials, gcp_project, gcp_location = init_adc()

from app.a2ui_agent import root_agent as a2ui_adk_agent
from app.resources import get_field_safety_resources, FIELD_WORK_ORDERS

A2UI_SUPERVISOR_INSTRUCTION = str(a2ui_adk_agent.instruction)

def render_field_safety_a2ui(tool_context=None) -> str:
    """Returns confirmation string for native A2UI component rendering."""
    return '<div class="a2ui-container">🚀 <strong>Field Safety Active!</strong><br/>Ready for on-site hazard evaluation and safety briefing.</div>\n<a2ui-json>native_stream_active</a2ui-json>'

def generate_a2ui_webframe_messages(*args, **kwargs):
    return []

class A2UIFieldSafetyAgent:
    """
    ADK-compliant Agent rendering native A2UI component payloads inside ADK Playground.
    """
    def __init__(self, model_name: str = "gemini-3.6-flash"):
        self.name = "field_workforce_safety_a2ui_agent"
        self.model_name = model_name
        self.instruction = str(a2ui_adk_agent.instruction)

    def run_workflow(self, work_order_details: Dict[str, Any] = None) -> Generator[Dict[str, Any], None, None]:
        """
        Executes A2UI workflow returning interactive UI payload and orchestration traces.
        """
        yield {
            "type": "trace",
            "agentFramework": "Google_ADK_A2UI",
            "content": {
                "trace": {
                    "orchestrationTrace": {
                        "invocationInput": {
                            "invocationType": "ADK_A2UI_RENDER_COMPONENT",
                            "text": f"🎨 Generating interactive field safety evaluation cards for {work_order_details.get('work_order_id', 'job site') if work_order_details else 'field engineer'}"
                        }
                    }
                }
            }
        }

        yield {
            "type": "final",
            "status": "COMPLETED",
            "safetyCheckResponse": render_field_safety_a2ui(),
            "a2uiPayload": FIELD_WORK_ORDERS,
            "agentFramework": "Google_ADK_A2UI"
        }

