# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Contains UI JSONL examples and templates for Field Workforce Safety A2UI cards (v0.8 / Material)."""

WORK_ORDER_OVERVIEW_EXAMPLE = r"""
[
  {
    "beginRendering": {
      "surfaceId": "field_safety_surface",
      "root": "root_card",
      "styles": {
        "primaryColor": "#1E3A8A",
        "font": "Inter, Roboto, sans-serif"
      }
    }
  },
  {
    "surfaceUpdate": {
      "surfaceId": "field_safety_surface",
      "components": [
        {
          "id": "root_card",
          "component": { "Card": { "child": "overview_col" } }
        },
        {
          "id": "overview_col",
          "component": {
            "Column": {
              "children": {
                "explicitList": [
                  "ov_title",
                  "ov_status",
                  "ov_assignee",
                  "ov_start",
                  "ov_end",
                  "ov_desc",
                  "ov_prio",
                  "ov_asset",
                  "ov_btn"
                ]
              }
            }
          }
        },
        {
          "id": "ov_title",
          "component": {
            "Text": {
              "text": { "literalString": "Work Order WO002 - Clayton Terminal Station" },
              "usageHint": "h2"
            }
          }
        },
        {
          "id": "ov_status",
          "component": {
            "Text": {
              "text": { "literalString": "Status: IN PROGRESS" },
              "usageHint": "caption"
            }
          }
        },
        {
          "id": "ov_assignee",
          "component": {
            "Text": {
              "text": { "literalString": "Assignee: Field Tech Crew" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ov_start",
          "component": {
            "Text": {
              "text": { "literalString": "Start: 2025-01-20 09:00 AM" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ov_end",
          "component": {
            "Text": {
              "text": { "literalString": "End: 2025-01-20 16:00 PM" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ov_desc",
          "component": {
            "Text": {
              "text": { "literalString": "Description: Circuit Breaker Contact Resistance Measurement & Maintenance" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ov_prio",
          "component": {
            "Text": {
              "text": { "literalString": "Priority: MEDIUM PRIORITY" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ov_asset",
          "component": {
            "Text": {
              "text": { "literalString": "Asset ID: CB-402" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ov_btn",
          "component": {
            "Button": {
              "child": "ov_btn_text",
              "action": {
                "name": "requestSafetyBriefing",
                "context": [
                  {
                    "key": "work_order_id",
                    "value": { "literalString": "WO002" }
                  }
                ]
              }
            }
          }
        },
        {
          "id": "ov_btn_text",
          "component": {
            "Text": {
              "text": { "literalString": "AI Safety Briefing" }
            }
          }
        }
      ]
    }
  }
]
"""

ASSIGNED_WORK_ORDERS_EXAMPLE = r"""
[
  {
    "beginRendering": {
      "surfaceId": "field_safety_surface",
      "root": "root_card",
      "styles": {
        "primaryColor": "#1E3A8A",
        "font": "Inter, Roboto, sans-serif"
      }
    }
  },
  {
    "surfaceUpdate": {
      "surfaceId": "field_safety_surface",
      "components": [
        {
          "id": "root_card",
          "component": { "Card": { "child": "assigned_col" } }
        },
        {
          "id": "assigned_col",
          "component": {
            "Column": {
              "children": {
                "explicitList": [
                  "assigned_title",
                  "assigned_sub",
                  "wo1_row",
                  "wo2_row",
                  "wo3_row"
                ]
              }
            }
          }
        },
        {
          "id": "assigned_title",
          "component": {
            "Text": {
              "text": { "literalString": "My Assigned Work Orders" },
              "usageHint": "h2"
            }
          }
        },
        {
          "id": "assigned_sub",
          "component": {
            "Text": {
              "text": { "literalString": "Current schedule (WO001, WO002, WO003 placeholder):" },
              "usageHint": "caption"
            }
          }
        },
        {
          "id": "wo1_row",
          "component": {
            "Text": {
              "text": { "literalString": "▸ WO001: Dandenong Substation (HIGH PRIORITY) - Transformer Maintenance" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "wo2_row",
          "component": {
            "Text": {
              "text": { "literalString": "▸ WO002: Clayton Terminal Station (MEDIUM PRIORITY) - Circuit Breaker Measurement" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "wo3_row",
          "component": {
            "Text": {
              "text": { "literalString": "▸ WO003: Thomastown Substation (CRITICAL PRIORITY) - Busbar Protection Testing" },
              "usageHint": "body"
            }
          }
        }
      ]
    }
  }
]
"""

EMERGENCY_WARNINGS_EXAMPLE = r"""
[
  {
    "beginRendering": {
      "surfaceId": "field_safety_surface",
      "root": "root_card",
      "styles": {
        "primaryColor": "#1E3A8A",
        "font": "Inter, Roboto, sans-serif"
      }
    }
  },
  {
    "surfaceUpdate": {
      "surfaceId": "field_safety_surface",
      "components": [
        {
          "id": "root_card",
          "component": { "Card": { "child": "alert_col" } }
        },
        {
          "id": "alert_col",
          "component": {
            "Column": {
              "children": {
                "explicitList": [
                  "alert_title",
                  "alert_status",
                  "alert_desc"
                ]
              }
            }
          }
        },
        {
          "id": "alert_title",
          "component": {
            "Text": {
              "text": { "literalString": "Regional Emergency Warnings (20km Radius)" },
              "usageHint": "h2"
            }
          }
        },
        {
          "id": "alert_status",
          "component": {
            "Text": {
              "text": { "literalString": "Severity Level: MINOR - ADVICE" },
              "usageHint": "h3"
            }
          }
        },
        {
          "id": "alert_desc",
          "component": {
            "Text": {
              "text": { "literalString": "VicEmergency Advice: Planned burn underway 15km east. Keep roads clear and monitor smoke levels." },
              "usageHint": "body"
            }
          }
        }
      ]
    }
  }
]
"""

HAZARDS_EXAMPLE = r"""
[
  {
    "beginRendering": {
      "surfaceId": "field_safety_surface",
      "root": "root_card",
      "styles": {
        "primaryColor": "#1E3A8A",
        "font": "Inter, Roboto, sans-serif"
      }
    }
  },
  {
    "surfaceUpdate": {
      "surfaceId": "field_safety_surface",
      "components": [
        {
          "id": "root_card",
          "component": { "Card": { "child": "haz_col" } }
        },
        {
          "id": "haz_col",
          "component": {
            "Column": {
              "children": {
                "explicitList": [
                  "haz_title",
                  "haz_risk",
                  "haz_item1",
                  "haz_item2"
                ]
              }
            }
          }
        },
        {
          "id": "haz_title",
          "component": {
            "Text": {
              "text": { "literalString": "Site Hazard Analysis & Required Controls" },
              "usageHint": "h2"
            }
          }
        },
        {
          "id": "haz_risk",
          "component": {
            "Text": {
              "text": { "literalString": "Overall Site Risk Level: HIGH RISK" },
              "usageHint": "h3"
            }
          }
        },
        {
          "id": "haz_item1",
          "component": {
            "Text": {
              "text": { "literalString": "▸ High Voltage Proximity (66kV): Maintain minimum 3m clearance and use insulated tools." },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "haz_item2",
          "component": {
            "Text": {
              "text": { "literalString": "▸ Slip & Trip Hazard (Wet Gravel): Wear steel-toe safety boots with anti-slip tread." },
              "usageHint": "body"
            }
          }
        }
      ]
    }
  }
]
"""

LOCATION_MAPS_EXAMPLE = r"""
[
  {
    "beginRendering": {
      "surfaceId": "field_safety_surface",
      "root": "root_card",
      "styles": {
        "primaryColor": "#1E3A8A",
        "font": "Inter, Roboto, sans-serif"
      }
    }
  },
  {
    "surfaceUpdate": {
      "surfaceId": "field_safety_surface",
      "components": [
        {
          "id": "root_card",
          "component": { "Card": { "child": "loc_col" } }
        },
        {
          "id": "loc_col",
          "component": {
            "Column": {
              "children": {
                "explicitList": [
                  "loc_title",
                  "loc_img",
                  "loc_map",
                  "loc_link",
                  "loc_addr",
                  "loc_gps",
                  "loc_notes"
                ]
              }
            }
          }
        },
        {
          "id": "loc_title",
          "component": {
            "Text": {
              "text": { "literalString": "Site Location: Dandenong Substation" },
              "usageHint": "h2"
            }
          }
        },
        {
          "id": "loc_img",
          "component": {
            "Image": {
              "url": {
                "literalString": "https://maps.googleapis.com/maps/api/staticmap?center=-37.915843,145.121741&zoom=15&size=600x320&scale=2&maptype=roadmap&markers=size:mid%7Ccolor:red%7C-37.915843,145.121741&key=YOUR_GOOGLE_MAPS_API_KEY"
              }
            }
          }
        },
        {
          "id": "loc_map",
          "component": {
            "WebFrameUrl": {
              "url": {
                "literalString": "/maps/embed?mode=place&q=Dandenong+Substation,+124+Substation+Road,+Dandenong+South+VIC+3175"
              }
            }
          }
        },
        {
          "id": "loc_link",
          "component": {
            "Text": {
              "text": {
                "literalString": "[🗺️ Open Interactive Map in Google Maps](https://www.google.com/maps/search/?api=1&query=Dandenong+Substation%2C+124+Substation+Road%2C+VIC+3175)"
              },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "loc_addr",
          "component": {
            "Text": {
              "text": { "literalString": "Street Address: 124 Substation Road, Dandenong South VIC 3175" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "loc_gps",
          "component": {
            "Text": {
              "text": { "literalString": "GPS Coordinates: 38.0125° S, 145.2250° E" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "loc_notes",
          "component": {
            "Text": {
              "text": { "literalString": "Access Notes: Enter via Gate 3 on Substation Road. Report to Site Control Room upon arrival." },
              "usageHint": "caption"
            }
          }
        }
      ]
    }
  }
]
"""

PPE_CHECKLIST_EXAMPLE = r"""
[
  {
    "beginRendering": {
      "surfaceId": "field_safety_surface",
      "root": "root_card",
      "styles": {
        "primaryColor": "#1E3A8A",
        "font": "Inter, Roboto, sans-serif"
      }
    }
  },
  {
    "surfaceUpdate": {
      "surfaceId": "field_safety_surface",
      "components": [
        {
          "id": "root_card",
          "component": { "Card": { "child": "ppe_col" } }
        },
        {
          "id": "ppe_col",
          "component": {
            "Column": {
              "children": {
                "explicitList": [
                  "ppe_title",
                  "ppe_sub",
                  "ppe_item1",
                  "ppe_item2",
                  "ppe_item3",
                  "ppe_item4"
                ]
              }
            }
          }
        },
        {
          "id": "ppe_title",
          "component": {
            "Text": {
              "text": { "literalString": "Mandatory PPE & Safety Gear Checklist" },
              "usageHint": "h2"
            }
          }
        },
        {
          "id": "ppe_sub",
          "component": {
            "Text": {
              "text": { "literalString": "Verify all equipment before entering work zone:" },
              "usageHint": "caption"
            }
          }
        },
        {
          "id": "ppe_item1",
          "component": {
            "Text": {
              "text": { "literalString": "✓ Hard Hat (Class 2 / AS/NZS 1801)" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ppe_item2",
          "component": {
            "Text": {
              "text": { "literalString": "✓ Insulated High-Voltage Gloves (Class 2, rated 17kV)" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ppe_item3",
          "component": {
            "Text": {
              "text": { "literalString": "✓ Arc-Flash Protective Suit & Face Shield (8 cal/cm² minimum)" },
              "usageHint": "body"
            }
          }
        },
        {
          "id": "ppe_item4",
          "component": {
            "Text": {
              "text": { "literalString": "✓ Steel-Toe Safety Boots & High-Visibility Vest" },
              "usageHint": "body"
            }
          }
        }
      ]
    }
  }
]
"""
