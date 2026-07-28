output "cloud_run_backend_url" {
  value       = google_cloud_run_v2_service.backend_service.uri
  description = "Public URL for the deployed Cloud Run Backend API"
}

output "firestore_database_name" {
  value       = google_firestore_database.database.name
  description = "Firestore Database Name"
}

output "agent_service_account" {
  value       = google_service_account.agent_sa.email
  description = "Service Account email used for Agent Platform execution"
}
