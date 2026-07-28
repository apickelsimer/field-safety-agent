# Terraform Configuration for GCP Field Workforce Safety AI Assistant
# Infrastructure for GCP Field Workforce Safety & Agent Platform

terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.15.0"
    }
  }
}

provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}

# Enable Required GCP Services
resource "google_project_service" "services" {
  for_each = toset([
    "aiplatform.googleapis.com",       # Vertex AI & Agent Engine / Reasoning Engine
    "firestore.googleapis.com",        # Firestore Database
    "run.googleapis.com",              # Cloud Run Backend
    "artifactregistry.googleapis.com", # Container Registry
    "cloudbuild.googleapis.com",       # Container builds
    "iam.googleapis.com"               # Identity & Access Management
  ])

  service            = each.key
  disable_on_destroy = false
}

# Provision Firestore Database (Native Mode)
resource "google_firestore_database" "database" {
  project     = var.gcp_project_id
  name        = "(default)"
  location_id = var.gcp_region
  type        = "FIRESTORE_NATIVE"

  depends_on = [google_project_service.services]
}

# Create IAM Service Account for Agent Platform & Cloud Run
resource "google_service_account" "agent_sa" {
  account_id   = "field-safety-agent-sa"
  display_name = "Field Workforce Safety Agent Service Account"
}

# Grant Vertex AI User & Firestore User roles to Service Account
resource "google_project_iam_member" "vertex_ai_user" {
  project = var.gcp_project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.agent_sa.email}"
}

resource "google_project_iam_member" "firestore_user" {
  project = var.gcp_project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${google_service_account.agent_sa.email}"
}

# Provision Cloud Run Backend Service
resource "google_cloud_run_v2_service" "backend_service" {
  name     = "field-workforce-safety-backend"
  location = var.gcp_region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.agent_sa.email

    containers {
      image = var.container_image

      resources {
        limits = {
          cpu    = "2000m"
          memory = "4Gi"
        }
      }

      env {
        name  = "GCP_PROJECT_ID"
        value = var.gcp_project_id
      }
      env {
        name  = "GCP_REGION"
        value = var.gcp_region
      }
      env {
        name  = "GOOGLE_CLOUD_LOCATION"
        value = "global"
      }
      env {
        name  = "GOOGLE_GENAI_USE_VERTEXAI"
        value = "true"
      }
      env {
        name  = "MODEL_NAME"
        value = "gemini-2.0-flash"
      }
    }
  }

  depends_on = [
    google_firestore_database.database,
    google_project_iam_member.vertex_ai_user
  ]
}

# Allow unauthenticated access for demo frontend connection
resource "google_cloud_run_v2_service_iam_member" "public_access" {
  name     = google_cloud_run_v2_service.backend_service.name
  location = google_cloud_run_v2_service.backend_service.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}
