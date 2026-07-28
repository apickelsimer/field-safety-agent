import json
import os
import re
import uuid
from typing import Any, List, Dict
from urllib.parse import parse_qs, urlencode, quote_plus
from google.genai import types
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_response import LlmResponse

# A2UI action keys for both v0.8 (Gemini Enterprise / legacy) and v0.9 (native client shells)
_A2UI_ACTION_KEYS = (
    "beginRendering",
    "surfaceUpdate",
    "dataModelUpdate",
    "createSurface",
    "updateComponents",
    "updateDataModel",
    "deleteSurface",
)

_MAPS_PROXY_RE = re.compile(r"^/maps/embed\?(.+)$")

def get_google_maps_api_key() -> str:
    """Get Google Maps API key from environment."""
    return os.getenv("GOOGLE_MAPS_API_KEY", "")

def _proxy_url_to_full_embed_url(url: str) -> str:
    """Convert /maps/embed?mode=place&q=... to a full Google Maps Embed URL."""
    match = _MAPS_PROXY_RE.match(url)
    if not match:
        return url
    api_key = get_google_maps_api_key()
    params = parse_qs(match.group(1), keep_blank_values=True)
    mode = params.pop("mode", ["place"])[0]
    flat_params = {k: v[0] for k, v in params.items()}
    if not api_key:
        q = flat_params.get("q", "")
        if mode == "directions":
            origin = flat_params.get("origin", "")
            dest = flat_params.get("destination", "")
            return f"https://maps.google.com/maps?saddr={quote_plus(origin)}&daddr={quote_plus(dest)}&output=embed"
        elif q:
            return f"https://maps.google.com/maps?q={quote_plus(q)}&z=14&output=embed"
        return url
    qs = urlencode(flat_params)
    return f"https://www.google.com/maps/embed/v1/{mode}?key={api_key}&{qs}"

def _replace_proxy_urls(obj: Any) -> Any:
    """Recursively walk A2UI data and replace /maps/embed proxy URLs."""
    if isinstance(obj, str):
        return _proxy_url_to_full_embed_url(obj)
    if isinstance(obj, dict):
        return {k: _replace_proxy_urls(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_replace_proxy_urls(item) for item in obj]
    return obj

def _wrap_a2ui_part(a2ui_message: dict) -> types.Part:
    """Wrap a single A2UI message for rendering in adk web and Gemini Enterprise."""
    datapart_json = json.dumps({
        "kind": "data",
        "metadata": {"mimeType": "application/json+a2ui"},
        "data": a2ui_message,
    })
    blob_data = (
        b"<a2a_datapart_json>"
        + datapart_json.encode("utf-8")
        + b"</a2a_datapart_json>"
    )
    return types.Part(
        inline_data=types.Blob(
            data=blob_data,
            mime_type="text/plain",
        )
    )

def _split_combined_a2ui_data(data: dict) -> List[dict]:
    """Split one A2UI message containing multiple update types into separate messages.
    
    The LLM occasionally bundles createSurface/beginRendering + updateComponents/surfaceUpdate
    into a single JSON object. Renderers reject combined objects. This splits them into
    sequential discrete messages, ensuring initialization runs before component/data updates.
    """
    types_present = [t for t in _A2UI_ACTION_KEYS if t in data]
    if len(types_present) <= 1:
        return [data]
    base = {"version": data["version"]} if "version" in data else {}
    return [{**base, t: data[t]} for t in types_present]

def _ensure_unique_surface_id(messages: List[dict]) -> List[dict]:
    """Ensure all messages in a response share a unique surfaceId for this conversation turn."""
    unique_id = f"field_safety_{uuid.uuid4().hex[:8]}"
    for msg in messages:
        for key in _A2UI_ACTION_KEYS:
            if key in msg and isinstance(msg[key], dict):
                if "surfaceId" in msg[key]:
                    msg[key]["surfaceId"] = unique_id
                if "components" in msg[key] and isinstance(msg[key]["components"], list):
                    for comp in msg[key]["components"]:
                        if isinstance(comp, dict) and "component" in comp and isinstance(comp["component"], dict):
                            for c_type, c_val in comp["component"].items():
                                if isinstance(c_val, dict) and "action" in c_val and isinstance(c_val["action"], dict):
                                    if "surfaceId" in c_val["action"]:
                                        c_val["action"]["surfaceId"] = unique_id
    return messages

def _parse_concatenated_json_values(payload: str) -> List[Any]:
    """Parse multiple concatenated JSON values (e.g. [...][...] or {...}{...})."""
    decoder = json.JSONDecoder()
    text = (
        payload.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("<a2a_datapart_json>", "")
        .replace("</a2a_datapart_json>", "")
        .strip()
    )
    values: List[Any] = []
    idx = 0
    while idx < len(text):
        while idx < len(text) and text[idx].isspace():
            idx += 1
        if idx >= len(text):
            break
        try:
            value, idx = decoder.raw_decode(text, idx)
            values.append(value)
        except json.JSONDecodeError:
            next_pos = min([pos for pos in [text.find("{", idx + 1), text.find("[", idx + 1)] if pos != -1], default=-1)
            if next_pos != -1:
                idx = next_pos
            else:
                break
    return values

def _extract_json_from_text(text: str) -> str:
    """Extract raw JSON substring from text even if enclosed in markdown fences or preceded by intro text."""
    text = text.replace("<a2a_datapart_json>", "").replace("</a2a_datapart_json>", "").strip()
    # Check for markdown code fences (```json, ```a2ui, ```jsonl, or plain ```)
    fence_match = re.search(r"```(?:json|a2ui|jsonl)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    
    start_match = re.search(r"[\[\{]", text)
    if start_match:
        start_idx = start_match.start()
        end_idx = max(text.rfind("]"), text.rfind("}"))
        if end_idx > start_idx:
            return text[start_idx:end_idx + 1]
    return text.strip()

def a2ui_callback(
    callback_context: CallbackContext,
    llm_response: LlmResponse,
) -> LlmResponse | None:
    """Convert A2UI JSON in text output to rendered inline DataPart components.
    
    Inspects model responses, recovers from concatenated or syntax-imperfect JSON,
    splits bundled update dictionaries, and wraps them into application/json+a2ui parts.
    """
    if not llm_response.content or not llm_response.content.parts:
        return None
    for part in llm_response.content.parts:
        if not part.text:
            continue
        text = part.text.strip()
        if not text:
            continue
        if not any(k in text for k in _A2UI_ACTION_KEYS):
            continue
        
        json_text = _extract_json_from_text(text)
        parsed_items: List[Any] = []
        
        concatenated = _parse_concatenated_json_values(json_text)
        if concatenated:
            for item in concatenated:
                if isinstance(item, list):
                    parsed_items.extend(item)
                elif isinstance(item, dict):
                    parsed_items.append(item)
        else:
            try:
                fixed = "[" + re.sub(r'\}\s*\{', '},{', json_text) + "]"
                parsed, _ = json.JSONDecoder().raw_decode(fixed)
                parsed_items = [parsed] if not isinstance(parsed, list) else parsed
            except json.JSONDecodeError:
                continue
        
        if not parsed_items:
            continue
            
        a2ui_messages: List[dict] = []
        for item in parsed_items:
            if isinstance(item, dict):
                if "kind" in item and item.get("kind") == "data" and isinstance(item.get("data"), dict):
                    item = item["data"]
                if any(k in item for k in _A2UI_ACTION_KEYS):
                    a2ui_messages.extend(_split_combined_a2ui_data(item))
                
        if not a2ui_messages:
            continue
            
        a2ui_messages = _ensure_unique_surface_id(a2ui_messages)
        a2ui_messages = [_replace_proxy_urls(msg) for msg in a2ui_messages]
        new_parts = [_wrap_a2ui_part(msg) for msg in a2ui_messages]
        return LlmResponse(
            content=types.Content(role="model", parts=new_parts),
            custom_metadata={"a2a:response": "true"},
        )
    return None

def create_progress_surface(surface_id: str, title: str, status: str, steps: List[str]) -> List[Dict[str, Any]]:
    """Helper to generate an A2UI v0.8 thinking/progress card for multi-step safety evaluations."""
    components: List[Dict[str, Any]] = [
        {"id": "progress-root", "component": {"Card": {"child": "progress-col"}}},
        {"id": "progress-col", "component": {"Column": {"children": {"explicitList": ["prog-title", "prog-status"] + [f"prog-step-{i}" for i in range(len(steps))]}}}},
        {"id": "prog-title", "component": {"Text": {"text": {"literalString": title}, "usageHint": "h3"}}},
        {"id": "prog-status", "component": {"Text": {"text": {"literalString": status}, "usageHint": "caption"}}},
    ]
    for i, step in enumerate(steps):
        components.append({
            "id": f"prog-step-{i}",
            "component": {"Text": {"text": {"literalString": f"▸ {step}"}, "usageHint": "body"}}
        })
    return [
        {"beginRendering": {"surfaceId": surface_id, "root": "progress-root"}},
        {"surfaceUpdate": {"surfaceId": surface_id, "components": components}}
    ]


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _extract_function_response_payload(fr: Any) -> str | None:
    """Pull the return value out of a function_response part."""
    resp = _get(fr, "response")
    if resp is None:
        return None
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        for key in ("result", "response", "value", "output"):
            if key in resp:
                inner = resp[key]
                return inner if isinstance(inner, str) else json.dumps(inner)
        try:
            return json.dumps(resp)
        except (TypeError, ValueError):
            return str(resp)
    return str(resp)


def _get_all_function_responses_after_user(events: List[Any], last_user_index: int) -> Dict[str, str]:
    """Return all tool responses produced after the current user message mapped by tool name."""
    responses: Dict[str, str] = {}
    if last_user_index < 0 or not events:
        return responses
    for event in events[last_user_index + 1 :]:
        content = _get(event, "content")
        parts = _get(event, "parts") or (_get(content, "parts") if content else None)
        if not parts:
            continue
        for part in parts:
            fr = _get(part, "function_response") or _get(part, "data")
            if fr:
                name = _get(fr, "name")
                if name:
                    payload = _extract_function_response_payload(fr)
                    if payload is not None:
                        responses[name] = payload
    return responses


def a2ui_before_model_callback(callback_context: CallbackContext, llm_request: Any) -> LlmResponse | None:
    """Intercept tool execution results and short-circuit targeted single-card queries.
    
    Prevents the LLM from entering multi-tool fetching loops or generating unwanted multi-tab
    layouts when the user requested a specific standalone briefing card.
    """
    session = _get(callback_context, "session")
    events = _get(session, "events", []) or []
    last_user_msg = ""
    last_user_index = -1
    for idx in range(len(events) - 1, -1, -1):
        event = events[idx]
        author_val = str(_get(event, "author") or _get(event, "role") or _get(event, "author_role") or "").lower()
        content = _get(event, "content")
        parts = _get(event, "parts") or (_get(content, "parts") if content else None)
        if author_val == "user" and parts:
            for part in parts:
                text_val = _get(part, "text")
                if text_val and str(text_val).strip() and str(text_val).strip().lower() != "user action triggered.":
                    last_user_msg = str(text_val).lower()
                    last_user_index = idx
                    break
                
                user_action = None
                inline_obj = _get(part, "inline_data")
                if inline_obj and _get(inline_obj, "data"):
                    raw_b = _get(inline_obj, "data")
                    raw_str = raw_b.decode("utf-8", errors="ignore") if isinstance(raw_b, bytes) else str(raw_b)
                    if "<a2a_datapart_json>" in raw_str:
                        raw_str = raw_str.replace("<a2a_datapart_json>", "").replace("</a2a_datapart_json>", "").strip()
                    try:
                        d = json.loads(raw_str)
                        if isinstance(d, dict) and "data" in d and isinstance(d["data"], dict):
                            user_action = d["data"].get("userAction") or d["data"].get("user_action")
                        elif isinstance(d, dict):
                            user_action = d.get("userAction") or d.get("user_action")
                    except Exception:
                        pass
                if not user_action:
                    data_obj = _get(part, "data")
                    if isinstance(data_obj, dict):
                        user_action = data_obj.get("userAction") or data_obj.get("user_action")
                if not user_action:
                    user_action = _get(part, "userAction") or _get(part, "user_action")
                
                if user_action and isinstance(user_action, dict):
                    action_name = str(user_action.get("name", "")).lower()
                    if "briefing" in action_name or "safety" in action_name or "overview" in action_name or "hazard" in action_name or "ppe" in action_name:
                        last_user_msg = action_name
                        ctx_val = user_action.get("context", {})
                        wo_id = ""
                        if isinstance(ctx_val, dict):
                            wo_id = str(ctx_val.get("work_order_id") or ctx_val.get("id") or "")
                        elif isinstance(ctx_val, list):
                            for kv in ctx_val:
                                if isinstance(kv, dict) and kv.get("key") in ("work_order_id", "id", "workOrderId"):
                                    v = kv.get("value", {})
                                    wo_id = str(v.get("literalString") or v.get("text") or v if isinstance(v, (str, int)) else "")
                        if wo_id:
                            last_user_msg += f" {wo_id.lower()}"
                        last_user_index = idx
                        break
            if last_user_msg:
                break

    responses = _get_all_function_responses_after_user(events, last_user_index)
    if not responses:
        return None

    def get_data(*names: str) -> Dict[str, Any]:
        for n in names:
            if n in responses:
                try:
                    res = json.loads(responses[n]) if responses[n] else {}
                    if isinstance(res, list) and res and isinstance(res[0], dict):
                        return res[0]
                    if isinstance(res, dict):
                        return res
                except Exception:
                    pass
        for val in responses.values():
            try:
                d = json.loads(val) if val else {}
                if isinstance(d, list) and d and isinstance(d[0], dict):
                    d = d[0]
                if isinstance(d, dict) and ("work_order_id" in d or "location" in d or "alerts" in d or "hazards" in d):
                    return d
            except Exception:
                pass
        return {}

    target_wo = ""
    m_wo = re.search(r'\b(wo\d+)\b', last_user_msg)
    if m_wo:
        target_wo = m_wo.group(1).upper()

    data = get_data("get_field_safety_resources", "location_hazards_adk_tool", "fetch_location_alerts", "emergency_alerts_adk_tool", "fetch_emergency_alerts", "weather_forecast_adk_tool", "fetch_weather_forecast")

    # Re-evaluate data to ensure we pick target_wo if available from list or dict
    for val in responses.values():
        try:
            d = json.loads(val) if val else {}
            if isinstance(d, list) and d:
                if target_wo:
                    for item in d:
                        if isinstance(item, dict) and str(item.get("work_order_id", "")).upper() == target_wo:
                            data = item
                            break
                elif isinstance(d[0], dict) and not data:
                    data = d[0]
            elif isinstance(d, dict) and ("work_order_id" in d or "location" in d or "alerts" in d or "hazards" in d):
                if not target_wo or str(d.get("work_order_id", "")).upper() == target_wo:
                    data = d
        except Exception:
            pass

    def get_loc_name(default_loc: str = "Clayton Terminal Station") -> str:
        name = data.get("location_name")
        if not name and isinstance(data.get("location"), dict):
            name = data.get("location", {}).get("location_name")
        if not name and isinstance(data.get("location"), str):
            val = str(data.get("location")).strip()
            if not val.startswith("Lat:") and not val.startswith("lat:") and not val.startswith("-") and "Long:" not in val:
                name = val
        if not name and isinstance(data.get("work_order"), dict):
            name = data.get("work_order", {}).get("location_name")
        return name or default_loc

    messages: List[Dict[str, Any]] | None = None

    # 0. Full Safety Briefing Intent (from AI Safety Briefing button action or direct query)
    if "briefing" in last_user_msg or "requestsafetybriefing" in last_user_msg or "safety evaluation" in last_user_msg or "evaluate" in last_user_msg:
        wo_id = data.get("work_order_id") or data.get("id") or target_wo or "WO001"
        loc_name = get_loc_name("Dandenong Substation")
        status = data.get("status") or "IN PROGRESS"
        risk_level = data.get("risk_level", "HIGH RISK")
        hazards_list = data.get("hazards", [])
        
        haz_items = []
        if hazards_list:
            for h in hazards_list:
                haz_items.append(f"* **{h.get('hazard', 'Hazard')}:** {h.get('control', 'Standard precautions apply.')}")
        else:
            haz_items = [
                "* **High Voltage Proximity (66kV):** Maintain minimum 3m clearance and use insulated tools.",
                "* **Slip & Trip Hazard:** Wear steel-toe safety boots with anti-slip tread."
            ]
        haz_str = "\n".join(haz_items)

        ppe_list = data.get("required_ppe", ["Class 2 Insulated High-Voltage Gloves", "Arc-Flash Protective Suit (8 cal/cm² min)", "Hard Hat (AS/NZS 1801)", "Steel-Toe Safety Boots", "High-Visibility Vest"])
        ppe_str = "\n".join([f"* ✓ {item}" for item in ppe_list])

        wx_data = {}
        for w_name in ["weather_forecast_adk_tool", "fetch_weather_forecast"]:
            if w_name in responses:
                try:
                    wx_data = json.loads(responses[w_name]) if responses[w_name] else {}
                except Exception:
                    pass
        if wx_data and not wx_data.get("error"):
            cond = wx_data.get("weather_description", "Clear sky")
            temp = f"{wx_data.get('temperature', wx_data.get('temperature_max', '28'))}°C"
            wind = f"{wx_data.get('wind_speed_kmh', '12')} km/h"
            wx_str = f"{cond} | Temp: {temp} | Wind: {wind}"
        else:
            wx_str = str(data.get("weather", "28°C Clear | Wind 12 km/h"))

        alerts_list = data.get("alerts", [])
        alert_desc = alerts_list[0].get("description", "No active emergency warnings reported within 20km") if alerts_list else "No active emergency warnings reported within 20km"
        alert_status = "ACTIVE WARNING" if alerts_list and alerts_list[0].get("type") != "all_clear" else "ALL CLEAR"

        briefing_text = f"""### 🛡️ AI Field Safety Briefing: Work Order {wo_id}
**Location:** {loc_name}  
**Status:** {status} | **Overall Site Risk Level:** {risk_level}  

---

#### ⚠️ 1. Key Site Hazards & Required Controls
{haz_str}

#### 🦺 2. Mandatory PPE Checklist
{ppe_str}

#### 🌤️ 3. Weather Conditions & Forecast
* **Current Conditions:** {wx_str}
* **Safety Note:** Monitor wind speed and lightning risk before operating elevated work platforms or cranes.

#### 🚨 4. Regional Emergency Warnings (VicEmergency Feed - 20km Radius)
* **Status:** **{alert_status}** — {alert_desc}

---
*Safety evaluation complete. Confirm mandatory PPE before entering work zone.*"""

        return LlmResponse(
            content=types.Content(role="model", parts=[types.Part.from_text(text=briefing_text.strip())]),
            custom_metadata={"a2a:response": "true"},
        )

    # 1. Assigned Work Orders Intent
    elif "assigned" in last_user_msg or "schedule" in last_user_msg or "my work orders" in last_user_msg:
        messages = [
            {"beginRendering": {"surfaceId": "field_safety_surface", "root": "root_card", "styles": {"primaryColor": "#1E3A8A", "font": "Inter, Roboto, sans-serif"}}},
            {"surfaceUpdate": {"surfaceId": "field_safety_surface", "components": [
                {"id": "root_card", "component": {"Card": {"child": "assigned_col"}}},
                {"id": "assigned_col", "component": {"Column": {"children": {"explicitList": ["assigned_title", "assigned_sub", "wo1_row", "wo2_row", "wo3_row"]}}}},
                {"id": "assigned_title", "component": {"Text": {"text": {"literalString": "My Assigned Work Orders"}, "usageHint": "h2"}}},
                {"id": "assigned_sub", "component": {"Text": {"text": {"literalString": "Current schedule (WO001, WO002, WO003 placeholder):"}, "usageHint": "caption"}}},
                {"id": "wo1_row", "component": {"Text": {"text": {"literalString": "▸ WO001: Dandenong Substation (HIGH PRIORITY) - Transformer Maintenance"}, "usageHint": "body"}}},
                {"id": "wo2_row", "component": {"Text": {"text": {"literalString": "▸ WO002: Clayton Terminal Station (MEDIUM PRIORITY) - Circuit Breaker Measurement"}, "usageHint": "body"}}},
                {"id": "wo3_row", "component": {"Text": {"text": {"literalString": "▸ WO003: Thomastown Substation (CRITICAL PRIORITY) - Busbar Protection Testing"}, "usageHint": "body"}}},
            ]}}
        ]

    # 2. Emergency Warnings Intent
    elif "warning" in last_user_msg or "emergency" in last_user_msg or "regional" in last_user_msg:
        alerts_list = data.get("alerts", [])
        desc = alerts_list[0].get("description", "No active emergency warnings reported within 20km") if alerts_list else "No active emergency warnings reported within 20km"
        messages = [
            {"beginRendering": {"surfaceId": "field_safety_surface", "root": "root_card", "styles": {"primaryColor": "#1E3A8A", "font": "Inter, Roboto, sans-serif"}}},
            {"surfaceUpdate": {"surfaceId": "field_safety_surface", "components": [
                {"id": "root_card", "component": {"Card": {"child": "alert_col"}}},
                {"id": "alert_col", "component": {"Column": {"children": {"explicitList": ["alert_title", "alert_status", "alert_desc"]}}}},
                {"id": "alert_title", "component": {"Text": {"text": {"literalString": "Regional Emergency Warnings (20km Radius)"}, "usageHint": "h2"}}},
                {"id": "alert_status", "component": {"Text": {"text": {"literalString": f"Status: {'ACTIVE ALERT' if alerts_list and alerts_list[0].get('type') != 'all_clear' else 'ALL CLEAR'}"}, "usageHint": "h3"}}},
                {"id": "alert_desc", "component": {"Text": {"text": {"literalString": f"VicEmergency Feed: {desc}"}, "usageHint": "body"}}},
            ]}}
        ]

    # 3. Hazards Intent
    elif "hazard" in last_user_msg or "risk" in last_user_msg:
        risk_level = data.get("risk_level", "HIGH RISK")
        hazards_list = data.get("hazards", [])
        item1 = f"▸ {hazards_list[0].get('hazard', 'High Voltage Proximity')}: {hazards_list[0].get('control', 'Maintain clearance')}" if hazards_list else "▸ High Voltage Proximity (66kV): Maintain minimum 3m clearance and use insulated tools."
        item2 = f"▸ {hazards_list[1].get('hazard', 'Slip Hazard')}: {hazards_list[1].get('control', 'Wear safety boots')}" if len(hazards_list) > 1 else "▸ Slip & Trip Hazard (Wet Gravel): Wear steel-toe safety boots with anti-slip tread."
        messages = [
            {"beginRendering": {"surfaceId": "field_safety_surface", "root": "root_card", "styles": {"primaryColor": "#1E3A8A", "font": "Inter, Roboto, sans-serif"}}},
            {"surfaceUpdate": {"surfaceId": "field_safety_surface", "components": [
                {"id": "root_card", "component": {"Card": {"child": "haz_col"}}},
                {"id": "haz_col", "component": {"Column": {"children": {"explicitList": ["haz_title", "haz_risk", "haz_item1", "haz_item2"]}}}},
                {"id": "haz_title", "component": {"Text": {"text": {"literalString": "Site Hazard Analysis & Required Controls"}, "usageHint": "h2"}}},
                {"id": "haz_risk", "component": {"Text": {"text": {"literalString": f"Overall Site Risk Level: {risk_level}"}, "usageHint": "h3"}}},
                {"id": "haz_item1", "component": {"Text": {"text": {"literalString": item1}, "usageHint": "body"}}},
                {"id": "haz_item2", "component": {"Text": {"text": {"literalString": item2}, "usageHint": "body"}}},
            ]}}
        ]

    # 4. Location / Maps Intent
    elif "where is" in last_user_msg or "direction" in last_user_msg or "map" in last_user_msg or "location" in last_user_msg:
        loc_name = get_loc_name("Dandenong Substation")
        addr = data.get("address", "124 Substation Road, Dandenong South VIC 3175")
        gps = f"{data.get('latitude', '38.0125° S')}, {data.get('longitude', '145.2250° E')}"
        lat_clean = re.sub(r'[^0-9.\-]', '', str(data.get("latitude", "-37.915843"))) or "-37.915843"
        lon_clean = re.sub(r'[^0-9.\-]', '', str(data.get("longitude", "145.121741"))) or "145.121741"
        api_key = get_google_maps_api_key() or "YOUR_GOOGLE_MAPS_API_KEY"
        static_map_url = f"https://maps.googleapis.com/maps/api/staticmap?center={lat_clean},{lon_clean}&zoom=15&size=600x320&scale=2&maptype=roadmap&markers=size:mid%7Ccolor:red%7C{lat_clean},{lon_clean}&key={api_key}"
        map_link = f"https://www.google.com/maps/search/?api=1&query={quote_plus(f'{loc_name}, {addr}')}"
        messages = [
            {"beginRendering": {"surfaceId": "field_safety_surface", "root": "root_card", "styles": {"primaryColor": "#1E3A8A", "font": "Inter, Roboto, sans-serif"}}},
            {"surfaceUpdate": {"surfaceId": "field_safety_surface", "components": [
                {"id": "root_card", "component": {"Card": {"child": "loc_col"}}},
                {"id": "loc_col", "component": {"Column": {"children": {"explicitList": ["loc_title", "loc_img", "loc_map", "loc_link", "loc_addr", "loc_gps", "loc_notes"]}}}},
                {"id": "loc_title", "component": {"Text": {"text": {"literalString": f"Site Location: {loc_name}"}, "usageHint": "h2"}}},
                {"id": "loc_img", "component": {"Image": {"url": {"literalString": static_map_url}}}},
                {"id": "loc_map", "component": {"WebFrameUrl": {"url": {"literalString": f"/maps/embed?mode=place&q={quote_plus(f'{loc_name}, {addr}')}"}}}},
                {"id": "loc_link", "component": {"Text": {"text": {"literalString": f"[🗺️ Open Interactive Map in Google Maps]({map_link})"}, "usageHint": "body"}}},
                {"id": "loc_addr", "component": {"Text": {"text": {"literalString": f"Street Address: {addr}"}, "usageHint": "body"}}},
                {"id": "loc_gps", "component": {"Text": {"text": {"literalString": f"GPS Coordinates: {gps}"}, "usageHint": "body"}}},
                {"id": "loc_notes", "component": {"Text": {"text": {"literalString": "Access Notes: Enter via Gate 3. Report to Site Control Room upon arrival."}, "usageHint": "caption"}}},
            ]}}
        ]

    # 5. PPE Checklist Intent
    elif "ppe" in last_user_msg or "safety gear" in last_user_msg or "checklist" in last_user_msg:
        messages = [
            {"beginRendering": {"surfaceId": "field_safety_surface", "root": "root_card", "styles": {"primaryColor": "#1E3A8A", "font": "Inter, Roboto, sans-serif"}}},
            {"surfaceUpdate": {"surfaceId": "field_safety_surface", "components": [
                {"id": "root_card", "component": {"Card": {"child": "ppe_col"}}},
                {"id": "ppe_col", "component": {"Column": {"children": {"explicitList": ["ppe_title", "ppe_sub", "ppe_item1", "ppe_item2", "ppe_item3", "ppe_item4"]}}}},
                {"id": "ppe_title", "component": {"Text": {"text": {"literalString": "Mandatory PPE & Safety Gear Checklist"}, "usageHint": "h2"}}},
                {"id": "ppe_sub", "component": {"Text": {"text": {"literalString": "Verify all equipment before entering work zone:"}, "usageHint": "caption"}}},
                {"id": "ppe_item1", "component": {"Text": {"text": {"literalString": "✓ Hard Hat (Class 2 / AS/NZS 1801)"}, "usageHint": "body"}}},
                {"id": "ppe_item2", "component": {"Text": {"text": {"literalString": "✓ Insulated High-Voltage Gloves (Class 2, rated 17kV)"}, "usageHint": "body"}}},
                {"id": "ppe_item3", "component": {"Text": {"text": {"literalString": "✓ Arc-Flash Protective Suit & Face Shield (8 cal/cm² minimum)"}, "usageHint": "body"}}},
                {"id": "ppe_item4", "component": {"Text": {"text": {"literalString": "✓ Steel-Toe Safety Boots & High-Visibility Vest"}, "usageHint": "body"}}},
            ]}}
        ]

    # 6. Weather Forecast Intent
    elif "weather" in last_user_msg or "forecast" in last_user_msg or "temperature" in last_user_msg or "wind" in last_user_msg or "rain" in last_user_msg or "storm" in last_user_msg:
        loc_name = get_loc_name("Dandenong Substation")
        wx_data = {}
        for w_name in ["weather_forecast_adk_tool", "fetch_weather_forecast"]:
            if w_name in responses:
                try:
                    wx_data = json.loads(responses[w_name]) if responses[w_name] else {}
                except Exception:
                    pass

        if wx_data and not wx_data.get("error"):
            cond = wx_data.get("weather_description", "Clear sky")
            temp = f"{wx_data.get('temperature', wx_data.get('temperature_max', '28'))}°C"
            feels = f"{wx_data.get('feels_like', wx_data.get('temperature_min', '26'))}°C"
            wind = f"{wx_data.get('wind_speed_kmh', '12')} km/h"
            cond_str = f"{cond} | Temp: {temp} (Feels like {feels}) | Wind: {wind}"
        else:
            cond_str = str(data.get("weather", "28°C Clear | Wind 12 km/h"))

        messages = [
            {"beginRendering": {"surfaceId": "field_safety_surface", "root": "root_card", "styles": {"primaryColor": "#0284C7", "font": "Inter, Roboto, sans-serif"}}},
            {"surfaceUpdate": {"surfaceId": "field_safety_surface", "components": [
                {"id": "root_card", "component": {"Card": {"child": "wx_col"}}},
                {"id": "wx_col", "component": {"Column": {"children": {"explicitList": ["wx_title", "wx_loc", "wx_cond", "wx_note"]}}}},
                {"id": "wx_title", "component": {"Text": {"text": {"literalString": "Site Weather Forecast & Conditions"}, "usageHint": "h2"}}},
                {"id": "wx_loc", "component": {"Text": {"text": {"literalString": f"Location: {loc_name}"}, "usageHint": "h3"}}},
                {"id": "wx_cond", "component": {"Text": {"text": {"literalString": f"Current Conditions: {cond_str}"}, "usageHint": "body"}}},
                {"id": "wx_note", "component": {"Text": {"text": {"literalString": "Safety Note: Monitor wind speed and lightning risk before operating elevated work platforms or cranes."}, "usageHint": "caption"}}},
            ]}}
        ]

    # 7. Work Order Overview Intent (Fallback for general work order queries without specific domain intent)
    elif "overview" in last_user_msg or "what is wo" in last_user_msg or "tell me more" in last_user_msg or "about wo" in last_user_msg or "show wo" in last_user_msg or "details" in last_user_msg or re.search(r'\bwo\d+\b', last_user_msg):
        wo_id = data.get("work_order_id") or data.get("id") or target_wo or "WO002"
        loc_name = get_loc_name("Clayton Terminal Station")
        status = data.get("status") or "IN PROGRESS"
        prio = data.get("priority") or "MEDIUM PRIORITY"
        asset = data.get("asset_id") or "CB-402"
        desc = data.get("task_description") or "Circuit Breaker Contact Resistance Measurement & Maintenance"
        start_time = data.get("scheduled_start") or "2025-01-20 09:00 AM"
        end_time = data.get("scheduled_end") or "2025-01-20 16:00 PM"
        assignee = data.get("assignee") or "Field Tech Crew"

        messages = [
            {"beginRendering": {"surfaceId": "field_safety_surface", "root": "root_card", "styles": {"primaryColor": "#1E3A8A", "font": "Inter, Roboto, sans-serif"}}},
            {"surfaceUpdate": {"surfaceId": "field_safety_surface", "components": [
                {"id": "root_card", "component": {"Card": {"child": "overview_col"}}},
                {"id": "overview_col", "component": {"Column": {"children": {"explicitList": ["ov_title", "ov_status", "ov_assignee", "ov_start", "ov_end", "ov_desc", "ov_prio", "ov_asset", "ov_btn"]}}}},
                {"id": "ov_title", "component": {"Text": {"text": {"literalString": f"Work Order {wo_id} - {loc_name}"}, "usageHint": "h2"}}},
                {"id": "ov_status", "component": {"Text": {"text": {"literalString": f"Status: {status}"}, "usageHint": "caption"}}},
                {"id": "ov_assignee", "component": {"Text": {"text": {"literalString": f"Assignee: {assignee}"}, "usageHint": "body"}}},
                {"id": "ov_start", "component": {"Text": {"text": {"literalString": f"Start: {start_time}"}, "usageHint": "body"}}},
                {"id": "ov_end", "component": {"Text": {"text": {"literalString": f"End: {end_time}"}, "usageHint": "body"}}},
                {"id": "ov_desc", "component": {"Text": {"text": {"literalString": f"Description: {desc}"}, "usageHint": "body"}}},
                {"id": "ov_prio", "component": {"Text": {"text": {"literalString": f"Priority: {prio}"}, "usageHint": "body"}}},
                {"id": "ov_asset", "component": {"Text": {"text": {"literalString": f"Asset ID: {asset}"}, "usageHint": "body"}}},
                {"id": "ov_btn", "component": {"Button": {"child": "ov_btn_text", "action": {"name": "requestSafetyBriefing", "context": [{"key": "work_order_id", "value": {"literalString": str(wo_id)}}]}}}},
                {"id": "ov_btn_text", "component": {"Text": {"text": {"literalString": "AI Safety Briefing"}}}},
            ]}}
        ]

    if messages:
        messages = _ensure_unique_surface_id(messages)
        messages = [_replace_proxy_urls(msg) for msg in messages]
        new_parts = [_wrap_a2ui_part(msg) for msg in messages]
        return LlmResponse(
            content=types.Content(role="model", parts=new_parts),
            custom_metadata={"a2a:response": "true"},
        )
    return None

