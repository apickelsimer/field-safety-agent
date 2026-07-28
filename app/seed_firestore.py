"""
Firestore Seeding Script for GCP Field Workforce Safety AI Assistant.
Reads CSV data files and uploads them into GCP Firestore collections.
"""

import os
import csv
import logging
from google.cloud import firestore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed_firestore")

def seed_firestore():
    project_id = os.getenv("GCP_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
    logger.info(f"Connecting to Firestore for project: {project_id or 'default'}")
    
    try:
        db = firestore.Client(project=project_id) if project_id else firestore.Client()
    except Exception as e:
        logger.error(f"Failed to connect to Firestore: {e}")
        return

    data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

    collections_map = {
        "work_orders.csv": ("work_orders", "work_order_id"),
        "locations.csv": ("locations", "location_name"),
        "hazards.csv": ("hazards", "hazard_id"),
        "incidents.csv": ("incidents", "incident_id"),
        "assets.csv": ("assets", "asset_id"),
        "location_hazards.csv": ("location_hazards", "location_hazard_id"),
        "control_measures.csv": ("control_measures", "control_measure_id"),
    }

    for csv_file, (collection_name, key_field) in collections_map.items():
        csv_path = os.path.join(data_dir, csv_file)
        if not os.path.exists(csv_path):
            logger.warning(f"File {csv_path} not found. Skipping.")
            continue

        logger.info(f"Seeding collection '{collection_name}' from {csv_file}...")
        batch = db.batch()
        count = 0
        with open(csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                doc_id = row.get(key_field)
                if doc_id:
                    doc_ref = db.collection(collection_name).document(doc_id)
                else:
                    doc_ref = db.collection(collection_name).document()
                
                # Convert lat/long numbers if present
                if "latitude" in row:
                    row["latitude"] = float(row["latitude"])
                if "longitude" in row:
                    row["longitude"] = float(row["longitude"])
                if "priority" in row:
                    row["priority"] = int(row["priority"])

                batch.set(doc_ref, row)
                count += 1

        batch.commit()
        logger.info(f"Successfully seeded {count} documents into '{collection_name}'.")

if __name__ == "__main__":
    seed_firestore()
