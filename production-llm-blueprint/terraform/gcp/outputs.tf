output "cluster_name" {
  value = google_container_cluster.main.name
}

output "kubeconfig_command" {
  value = "gcloud container clusters get-credentials ${google_container_cluster.main.name} --region ${var.region} --project ${var.project_id}"
}

output "registry" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "models_bucket" {
  value = google_storage_bucket.models.name
}

output "model_armor_template" {
  value = google_model_armor_template.bank.id
}

output "agent_settings" {
  description = "Values for the agent's ConfigMap on Google Cloud (k8s/overlays/gcp)."
  value = {
    LLM_PROVIDER         = "vertex"
    VERTEX_PROJECT_ID    = var.project_id
    VERTEX_REGION        = "global"
    MODEL_ARMOR_TEMPLATE = google_model_armor_template.bank.id
  }
}
