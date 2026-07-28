variable "gcp_project_id" {
  type        = string
  description = "GCP Project ID to deploy the Field Workforce Safety AI Assistant"
}

variable "gcp_region" {
  type        = string
  default     = "us-central1"
  description = "GCP Region for Cloud Run and Vertex AI services"
}

variable "container_image" {
  type        = string
  default     = "gcr.io/google-samples/field-workforce-safety-backend:latest"
  description = "Container image URI for Cloud Run deployment"
}
