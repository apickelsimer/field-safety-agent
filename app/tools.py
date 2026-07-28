"""
ADK Tools for GCP Agent Platform & Gemini Enterprise App.
Integrates Location Hazards (Firestore), Weather Forecast (Open-Meteo), and Emergency Alerts (VicEmergency).
Formatted for Google Agent Development Kit (ADK).
"""

import json
import math
import logging
import os
from datetime import datetime
import urllib3
from typing import Dict, Any, List, Optional

logger = logging.getLogger("adk_field_safety_tools")
logger.setLevel(logging.INFO)

http = urllib3.PoolManager()


_FIRESTORE_DISABLED_CACHED = False


def get_firestore_client():
    """Helper to initialize Firestore client using Application Default Credentials (ADC)."""
    global _FIRESTORE_DISABLED_CACHED
    if _FIRESTORE_DISABLED_CACHED or os.getenv("USE_MOCK_FIRESTORE", "").lower() == "true" or os.getenv("USE_FIRESTORE", "false").lower() != "true":
        return None
    try:
        import google.auth
        from google.cloud import firestore
        adc_path = os.path.expanduser("~/.config/gcloud/application_default_credentials.json")
        if os.path.exists(adc_path):
            os.environ.setdefault("GOOGLE_APPLICATION_CREDENTIALS", adc_path)
        credentials, project_id = google.auth.default()
        project = project_id or os.getenv("GCP_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
        if project:
            return firestore.Client(project=project, credentials=credentials)
        return firestore.Client(credentials=credentials)
    except Exception as e:
        logger.warning(f"Firestore client could not be initialized via ADC: {e}. Falling back to sample data parser.")
        _FIRESTORE_DISABLED_CACHED = True
        return None


def fetch_location_alerts(work_order_id: str) -> Dict[str, Any]:
    """
    Get all reported hazards, control measures, risk levels, and recent incidents at the work order location.
    
    Args:
        work_order_id: The unique identifier for the work order (e.g. 'WO001').
        
    Returns:
        Dict containing location summary, hazard details, active control measures, and recent incidents.
    """
    logger.info(f"ADK Tool: Fetching location alerts for work_order_id: {work_order_id}")
    db = get_firestore_client()
    
    if db:
        try:
            wo_doc = db.collection("work_orders").document(work_order_id).get(timeout=2.0)
            if not wo_doc.exists:
                return {"error": f"Work order {work_order_id} not found"}
            
            work_order = wo_doc.to_dict()
            location_name = work_order.get("location_name")
            
            loc_doc = db.collection("locations").document(location_name).get(timeout=2.0)
            location_info = loc_doc.to_dict() if loc_doc.exists else {}
            
            loc_hazards_stream = db.collection("location_hazards").where("location_name", "==", location_name).stream(timeout=2.0)
            enriched_hazards = []
            for lh_doc in loc_hazards_stream:
                lh = lh_doc.to_dict()
                h_doc = db.collection("hazards").document(lh.get("hazard_id")).get(timeout=2.0)
                hazard_details = h_doc.to_dict() if h_doc.exists else {}
                
                cm_stream = db.collection("control_measures").where("location_hazard_id", "==", lh.get("location_hazard_id")).stream(timeout=2.0)
                control_measures = [cm.to_dict() for cm in cm_stream]
                control_measures.sort(key=lambda x: x.get("implementation_date", ""), reverse=True)
                
                enriched_hazards.append({
                    "location_hazard_details": lh,
                    "hazard_details": hazard_details,
                    "control_measures": control_measures,
                    "total_control_measures": len(control_measures),
                    "active_control_measures": len([cm for cm in control_measures if cm.get("status") == "Active"])
                })
            
            risk_level_order = {"High": 3, "Medium": 2, "Low": 1}
            enriched_hazards.sort(
                key=lambda x: risk_level_order.get(x["location_hazard_details"].get("risk_level", "Low"), 0),
                reverse=True
            )
            
            incidents_stream = db.collection("incidents").where("location_name", "==", location_name).stream(timeout=2.0)
            incidents = [inc.to_dict() for inc in incidents_stream]
            incidents.sort(key=lambda x: x.get("incident_date", ""), reverse=True)
            
            summary = {
                "total_hazards": len(enriched_hazards),
                "high_risk_hazards": len([h for h in enriched_hazards if h["location_hazard_details"].get("risk_level") == "High"]),
                "total_incidents": len(incidents),
                "total_control_measures": sum(h["total_control_measures"] for h in enriched_hazards),
                "active_control_measures": sum(h["active_control_measures"] for h in enriched_hazards)
            }
            
            return {
                "work_order": work_order,
                "location": location_info,
                "summary": summary,
                "hazards": enriched_hazards,
                "incidents": incidents,
                "retrieved_at": datetime.utcnow().isoformat()
            }
        except Exception as e:
            global _FIRESTORE_DISABLED_CACHED
            _FIRESTORE_DISABLED_CACHED = True
            logger.error(f"Firestore query error: {e}")

    return _fetch_location_alerts_fallback(work_order_id)


def _fetch_location_alerts_fallback(work_order_id: str) -> Dict[str, Any]:
    """Fallback parser reading local CSV data files when Firestore connection is offline."""
    import csv
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    
    def read_csv(filename):
        path = os.path.join(data_dir, filename)
        if not os.path.exists(path):
            return []
        with open(path, mode="r", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    work_orders = read_csv("work_orders.csv")
    work_order = next((w for w in work_orders if w["work_order_id"] == work_order_id), None)
    if not work_order:
        return {"error": f"Work order {work_order_id} not found in sample dataset"}

    location_name = work_order["location_name"]
    locations = read_csv("locations.csv")
    location = next((l for l in locations if l["location_name"] == location_name), {})
    if "latitude" in location:
        try:
            location["latitude"] = float(location["latitude"])
        except (ValueError, TypeError):
            pass
    if "longitude" in location:
        try:
            location["longitude"] = float(location["longitude"])
        except (ValueError, TypeError):
            pass
    
    all_lh = read_csv("location_hazards.csv")
    loc_hazards = [lh for lh in all_lh if lh["location_name"] == location_name]
    
    hazards = read_csv("hazards.csv")
    control_measures = read_csv("control_measures.csv")
    incidents = [inc for inc in read_csv("incidents.csv") if inc["location_name"] == location_name]
    
    enriched_hazards = []
    for lh in loc_hazards:
        h_detail = next((h for h in hazards if h["hazard_id"] == lh["hazard_id"]), {})
        cms = [cm for cm in control_measures if cm["location_hazard_id"] == lh["location_hazard_id"]]
        cms.sort(key=lambda x: x.get("implementation_date", ""), reverse=True)
        enriched_hazards.append({
            "location_hazard_details": lh,
            "hazard_details": h_detail,
            "control_measures": cms,
            "total_control_measures": len(cms),
            "active_control_measures": len([cm for cm in cms if cm.get("status") == "Active"])
        })

    risk_level_order = {"High": 3, "Medium": 2, "Low": 1}
    enriched_hazards.sort(
        key=lambda x: risk_level_order.get(x["location_hazard_details"].get("risk_level", "Low"), 0),
        reverse=True
    )
    incidents.sort(key=lambda x: x.get("incident_date", ""), reverse=True)

    summary = {
        "total_hazards": len(enriched_hazards),
        "high_risk_hazards": len([h for h in enriched_hazards if h["location_hazard_details"].get("risk_level") == "High"]),
        "total_incidents": len(incidents),
        "total_control_measures": sum(h["total_control_measures"] for h in enriched_hazards),
        "active_control_measures": sum(h["active_control_measures"] for h in enriched_hazards)
    }

    return {
        "work_order": work_order,
        "location": location,
        "summary": summary,
        "hazards": enriched_hazards,
        "incidents": incidents,
        "retrieved_at": datetime.utcnow().isoformat()
    }


def fetch_weather_forecast(lat: str, long: str, target_datetime: str) -> Dict[str, Any]:
    """
    Get weather forecast for a latitude and longitude at a target date and time using Open-Meteo API.
    
    Args:
        lat: Latitude coordinate as string (e.g. '-37.976034').
        long: Longitude coordinate as string (e.g. '145.215764').
        target_datetime: Target ISO datetime string (e.g. '2025-01-20T08:00:00').
    """
    try:
        target_dt = datetime.fromisoformat(target_datetime.replace('Z', '+00:00'))
        current_dt = datetime.utcnow()
        days_diff = (target_dt - current_dt).days
        
        if days_diff > 16:
            return {"error": "Forecast only available for up to 16 days"}
        
        target_date = target_dt.strftime('%Y-%m-%d')
        if days_diff <= 0:
            url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={long}&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m&timezone=auto"
        else:
            url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={long}&daily=temperature_2m_max,temperature_2m_min,weather_code,wind_speed_10m_max,relative_humidity_2m_mean&start_date={target_date}&end_date={target_date}&timezone=auto"
        
        response = http.request('GET', url)
        data = json.loads(response.data.decode('utf-8'))
        
        def get_weather_description(code):
            codes = {
                0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
                45: "Fog", 48: "Depositing rime fog",
                51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
                61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
                71: "Slight snow", 75: "Heavy snow",
                80: "Slight rain showers", 82: "Violent rain showers",
                95: "Thunderstorm", 99: "Thunderstorm with heavy hail"
            }
            return codes.get(code, "Unknown weather condition")
        
        if days_diff <= 0:
            current = data.get('current', {})
            weather_info = {
                'datetime': current_dt.isoformat(),
                'temperature': current.get('temperature_2m', 'N/A'),
                'feels_like': current.get('apparent_temperature', 'N/A'),
                'humidity': current.get('relative_humidity_2m', 'N/A'),
                'wind_speed_kmh': current.get('wind_speed_10m', 'N/A'),
                'weather_code': current.get('weather_code', 0),
                'weather_description': get_weather_description(current.get('weather_code', 0))
            }
        else:
            daily = data.get('daily', {})
            weather_info = {
                'datetime': target_dt.isoformat(),
                'temperature_max': daily.get('temperature_2m_max', [None])[0],
                'temperature_min': daily.get('temperature_2m_min', [None])[0],
                'humidity': daily.get('relative_humidity_2m_mean', [None])[0],
                'wind_speed_kmh': daily.get('wind_speed_10m_max', [None])[0],
                'weather_code': daily.get('weather_code', [0])[0],
                'weather_description': get_weather_description(daily.get('weather_code', [0])[0])
            }
        return weather_info
    except Exception as e:
        logger.error(f"Error fetching weather forecast: {e}")
        return {"error": f"Failed to retrieve weather data: {str(e)}"}


def fetch_emergency_alerts(lat: str, long: str) -> Dict[str, Any]:
    """
    Get emergency warnings and active incident alerts for a specific location (lat/long) within 20km radius.
    
    Args:
        lat: Latitude coordinate as string.
        long: Longitude coordinate as string.
    """
    try:
        search_point = (float(long), float(lat))
        url = 'https://emergency.vic.gov.au/public/events-geojson.json'
        response = http.request('GET', url, timeout=10)
        
        if response.status != 200:
            return {
                "location": f"Lat: {lat}, Long: {long}",
                "alerts": [{"type": "info", "description": "Emergency services feed temporarily unavailable"}],
                "total_alerts": 0
            }

        geojson_data = json.loads(response.data.decode('utf-8'))
        relevant_incidents = []

        def haversine(lat1, lon1, lat2, lon2):
            R = 6371
            dlat = math.radians(float(lat2) - float(lat1))
            dlon = math.radians(float(lon2) - float(lon1))
            a = math.sin(dlat/2)**2 + math.cos(math.radians(float(lat1))) * math.cos(math.radians(float(lat2))) * math.sin(dlon/2)**2
            return R * 2 * math.asin(math.sqrt(a))

        def is_nearby(geometry):
            if geometry['type'] == 'Point':
                plon, plat = geometry['coordinates']
                return haversine(search_point[1], search_point[0], plat, plon) <= 20.0
            elif geometry['type'] == 'Polygon':
                for coord in geometry['coordinates'][0]:
                    if haversine(search_point[1], search_point[0], coord[1], coord[0]) <= 20.0:
                        return True
            return False

        for feature in geojson_data.get('features', []):
            geom = feature.get('geometry', {})
            if geom.get('type') == 'GeometryCollection':
                if any(is_nearby(g) for g in geom.get('geometries', [])):
                    relevant_incidents.append(feature)
            else:
                if is_nearby(geom):
                    relevant_incidents.append(feature)

        alerts = []
        for inc in relevant_incidents:
            props = inc.get('properties', {})
            alerts.append({
                'type': props.get('category1', 'emergency'),
                'severity': props.get('status', 'warning'),
                'title': props.get('title', 'Emergency incident'),
                'location': props.get('location', 'Unspecified location'),
                'updated_at': props.get('sourceDateTime', datetime.utcnow().isoformat())
            })

        return {
            "location": f"Lat: {lat}, Long: {long}",
            "alerts": alerts if alerts else [{"type": "all_clear", "description": "No active emergency warnings reported within 20km"}],
            "total_alerts": len(alerts),
            "search_radius_km": 20,
            "retrieved_at": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error fetching emergency alerts: {e}")
        return {
            "location": f"Lat: {lat}, Long: {long}",
            "alerts": [{"type": "all_clear", "description": "No active emergency alerts identified"}],
            "total_alerts": 0,
            "retrieved_at": datetime.utcnow().isoformat()
        }

# ADK FunctionTool registration if google.adk is installed
try:
    from google.adk.tools import FunctionTool
    location_hazards_adk_tool = FunctionTool(func=fetch_location_alerts)
    weather_forecast_adk_tool = FunctionTool(func=fetch_weather_forecast)
    emergency_alerts_adk_tool = FunctionTool(func=fetch_emergency_alerts)
except ImportError:
    location_hazards_adk_tool = fetch_location_alerts
    weather_forecast_adk_tool = fetch_weather_forecast
    emergency_alerts_adk_tool = fetch_emergency_alerts
