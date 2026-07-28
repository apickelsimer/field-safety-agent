#!/usr/bin/env bash
# ==============================================================================
# Generic Cloud Run Deployment Script for Field Workforce Safety Agent
# ==============================================================================
# This script builds and deploys the backend service to Google Cloud Run using
# source-based deployment (gcloud run deploy --source .), which automatically
# handles container building via Cloud Build or Buildpacks.
#
# Usage:
#   ./scripts/deploy_cloudrun.sh [PROJECT_ID] [REGION] [SERVICE_NAME]
#
# Examples:
#   ./scripts/deploy_cloudrun.sh my-gcp-project us-central1
#   ./scripts/deploy_cloudrun.sh my-gcp-project us-central1 field-safety-backend
# ==============================================================================

set -eo pipefail

# 1. Load environment variables from .env if present
if [ -f ".env" ]; then
  echo "📄 Loading environment configuration from .env..."
  export $(grep -v '^#' .env | xargs)
fi

# 2. Resolve parameters (CLI arguments take precedence over .env or gcloud defaults)
PROJECT_ID=${1:-${GCP_PROJECT_ID:-$(gcloud config get-value project 2>/dev/null)}}
REGION=${2:-${GCP_REGION:-"us-central1"}}
SERVICE_NAME=${3:-"field-workforce-safety-backend"}

if [ -z "$PROJECT_ID" ] || [ "$PROJECT_ID" = "(unset)" ]; then
  echo "❌ Error: GCP Project ID is required."
  echo ""
  echo "Usage: $0 <PROJECT_ID> [REGION] [SERVICE_NAME]"
  echo "Or configure GCP_PROJECT_ID in your local .env file (see .env.example)."
  exit 1
fi

echo "============================================================"
echo "🚀 Deploying Field Workforce Safety Agent to Cloud Run"
echo "Project ID:   $PROJECT_ID"
echo "Region:       $REGION"
echo "Service Name: $SERVICE_NAME"
echo "============================================================"

# 3. Enable required GCP API services
echo "🔧 Verifying and enabling required GCP APIs..."
gcloud services enable \
  aiplatform.googleapis.com \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  firestore.googleapis.com \
  --project="$PROJECT_ID"

# 4. Optional: Seed sample data into Firestore if enabled
if [ "${USE_FIRESTORE:-false}" = "true" ] && [ -f "app/seed_firestore.py" ]; then
  echo "🌱 Seeding sample data into GCP Firestore (if Application Default Credentials allow)..."
  export GCP_PROJECT_ID="$PROJECT_ID"
  if command -v uv &> /dev/null; then
    uv run python app/seed_firestore.py || echo "⚠️ Note: Firestore seeding skipped or requires logged-in gcloud user with datastore permissions."
  else
    python3 app/seed_firestore.py || echo "⚠️ Note: Firestore seeding skipped or requires logged-in gcloud user with datastore permissions."
  fi
fi

# 5. Build and deploy directly from source to Cloud Run
echo "📦 Building and deploying service to GCP Cloud Run..."

# Construct environment variable payload
ENV_VARS="GCP_PROJECT_ID=$PROJECT_ID,GCP_REGION=$REGION,GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=${GOOGLE_CLOUD_LOCATION:-global},GOOGLE_GENAI_USE_VERTEXAI=${GOOGLE_GENAI_USE_VERTEXAI:-true},USE_FIRESTORE=${USE_FIRESTORE:-true},USE_MOCK_FIRESTORE=${USE_MOCK_FIRESTORE:-false}"

if [ -n "$MODEL_NAME" ]; then
  ENV_VARS="$ENV_VARS,MODEL_NAME=$MODEL_NAME"
fi

if [ -n "$GOOGLE_MAPS_API_KEY" ]; then
  ENV_VARS="$ENV_VARS,GOOGLE_MAPS_API_KEY=$GOOGLE_MAPS_API_KEY"
fi

gcloud run deploy "$SERVICE_NAME" \
  --source . \
  --platform managed \
  --region "$REGION" \
  --allow-unauthenticated \
  --memory "4Gi" \
  --set-env-vars="$ENV_VARS" \
  --project="$PROJECT_ID"

# 6. Retrieve public service endpoint and configure self-referencing URLs
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" --platform managed --region "$REGION" --format 'value(status.url)' --project="$PROJECT_ID")

if [ -n "$SERVICE_URL" ]; then
  echo "🔗 Configuring self-referencing public URLs (AGENT_URL, APP_URL)..."
  gcloud run services update "$SERVICE_NAME" \
    --region "$REGION" \
    --update-env-vars="AGENT_URL=$SERVICE_URL,APP_URL=$SERVICE_URL" \
    --project="$PROJECT_ID" --quiet || echo "⚠️ Note: Could not update self-referencing URLs."
fi

# 7. Update local metadata file for developer convenience
if [ -f "deployment_metadata.json" ]; then
  echo "📝 Updating local deployment_metadata.json..."
  python3 -c "
import json, os
try:
    with open('deployment_metadata.json', 'r') as f:
        data = json.load(f)
except Exception:
    data = {}
data['deployment_target'] = 'cloud_run'
data['is_a2a'] = True
data['cloud_run_service_name'] = '$SERVICE_NAME'
data['service_url'] = '$SERVICE_URL'
data.pop('remote_agent_runtime_id', None)
with open('deployment_metadata.json', 'w') as f:
    json.dump(data, f, indent=2)
" || true
fi

echo "============================================================"
echo "✅ Cloud Run Deployment Successfully Completed!"
echo "Service Name:         $SERVICE_NAME"
echo "Region:               $REGION"
echo "Public REST Endpoint: $SERVICE_URL"
echo "WebSocket Endpoint:   ${SERVICE_URL/https:/wss:}/ws/safetycheck"
echo "============================================================"
