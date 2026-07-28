"""
Field Workforce Safety Data Resources Tool.
Provides work orders, asset status, location hazards, and PPE requirements.
"""

FIELD_WORK_ORDERS = [
    {
        "work_order_id": "WO001",
        "asset_id": "TR-8821",
        "description": "Transformer Oil Leak Repair & Thermal Check",
        "location_name": "Dandenong Substation",
        "priority": "HIGH",
        "status": "SCHEDULED",
        "hazard_level": "WARNING",
        "issue": "High voltage transformer oil leakage and hot spot detected",
        "required_ppe": ["Insulated Arc Flash Suit", "Dielectric Gloves (Class 4)", "Safety Glasses", "Hard Hat"],
        "weather": "28°C Clear | Wind 12 km/h"
    },
    {
        "work_order_id": "WO002",
        "asset_id": "CB-402",
        "description": "Circuit Breaker Contact Resistance Measurement",
        "location_name": "Clayton Terminal Station",
        "priority": "MEDIUM",
        "status": "IN_PROGRESS",
        "hazard_level": "LOW",
        "issue": "Routine preventive maintenance check",
        "required_ppe": ["Standard Flame-Resistant Workwear", "Safety Boots", "Safety Glasses"],
        "weather": "22°C Partly Cloudy | Wind 8 km/h"
    },
    {
        "work_order_id": "WO004",
        "asset_id": "TX-109",
        "description": "Emergency High Voltage Bushing Sparking Repair",
        "location_name": "Noble Park Substation",
        "priority": "URGENT",
        "status": "EMERGENCY",
        "hazard_level": "CRITICAL",
        "issue": "Active high-voltage electrical arcing and severe shock risk",
        "required_ppe": ["Category 4 Arc Flash Suit", "Insulated Rubber Gloves (40kV)", "Full Face Shield", "Respirator"],
        "weather": "34°C Extreme Heat Warning | Wind 25 km/h"
    }
]

import os
import csv

def _load_work_orders() -> list[dict]:
    """Load work orders from static CSV if available, enriched with detailed field data."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_path = os.path.join(base_dir, "data", "work_orders.csv")
    
    # Map of rich field data from FIELD_WORK_ORDERS
    rich_map = {wo["work_order_id"].upper(): wo for wo in FIELD_WORK_ORDERS}
    
    if os.path.exists(csv_path):
        try:
            with open(csv_path, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                result = []
                for row in reader:
                    wo_id = row.get("work_order_id", "").strip().upper()
                    if wo_id in rich_map:
                        result.append(rich_map[wo_id])
                    else:
                        result.append({
                            "work_order_id": row.get("work_order_id", ""),
                            "asset_id": row.get("asset_id", ""),
                            "description": row.get("description", ""),
                            "location_name": row.get("location_name", ""),
                            "priority": row.get("priority", ""),
                            "status": row.get("status", ""),
                            "hazard_level": "WARNING",
                            "issue": row.get("description", ""),
                            "required_ppe": ["Standard Safety Gear", "Hard Hat", "Safety Boots"],
                            "weather": "25°C Clear"
                        })
                return result
        except Exception:
            pass
    return FIELD_WORK_ORDERS

def get_field_safety_resources(work_order_id: str = "") -> list[dict]:
    """Get field workforce safety work orders and site hazard status.
    
    Args:
        work_order_id: Optional specific work order ID to fetch (e.g. 'WO001', 'WO002'). If empty, returns all work orders.
        
    Returns:
        List of work order dictionaries matching the request.
    """
    all_orders = _load_work_orders()
    if not work_order_id:
        return all_orders
    
    target_id = work_order_id.strip().upper()
    filtered = [wo for wo in all_orders if wo.get("work_order_id", "").upper() == target_id]
    if not filtered:
        # Fallback partial match if user typed e.g. "1" or "001"
        filtered = [wo for wo in all_orders if target_id in wo.get("work_order_id", "").upper()]
    return filtered if filtered else all_orders

