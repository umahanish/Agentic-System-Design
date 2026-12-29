output "projects" {
  description = "Project ids for each tier."
  value       = { for k, p in google_project.this : k => p.project_id }
}

output "gke_cluster" {
  description = "Regional GKE cluster for the agent runtime (Phase 3)."
  value       = google_container_cluster.agents.name
}

output "fhir_store" {
  description = "Full FHIR store name for the MCP server's FHIR_STORE variable."
  value       = google_healthcare_fhir_store.r4.id
}

output "sql_connection_name" {
  description = "Cloud SQL connection name for the Cloud SQL Auth Proxy sidecar."
  value       = google_sql_database_instance.primary.connection_name
}

output "redis_host" {
  description = "Memorystore private IP (TLS on port 6378)."
  value       = google_redis_instance.session.host
}

output "workload_service_accounts" {
  description = "Google service accounts to put in the Kubernetes service account annotations."
  value       = { for k, sa in google_service_account.workload : k => sa.email }
}

output "agent_tasks_subscription" {
  description = "Pub/Sub subscription KEDA scales on."
  value       = google_pubsub_subscription.agent_tasks.name
}

output "folder_id" {
  description = "The healthcare folder (folders/NNN), input to the Phase 5 audit vault."
  value       = google_folder.healthcare.name
}

output "logging_kms_key" {
  description = "CMEK key for the Phase 5 audit vault log bucket."
  value       = google_kms_crypto_key.keys["logging"].id
}
