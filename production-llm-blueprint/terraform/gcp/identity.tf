# Steps 07 and 08: each Kubernetes service account is its own IAM principal (Workload Identity
# Federation for GKE). No Google service account keys, no annotations, no node identity in pods.

resource "google_project_iam_member" "agent" {
  for_each = toset([
    "roles/aiplatform.user", # call Claude on Vertex AI
    "roles/modelarmor.user", # screen prompts and answers with Model Armor
  ])
  project = var.project_id
  role    = each.value
  member  = local.wi_principal["agent"]
}

resource "google_storage_bucket_iam_member" "vllm_models" {
  bucket = google_storage_bucket.models.name
  role   = "roles/storage.objectViewer"
  member = local.wi_principal["vllm"]
}

resource "google_secret_manager_secret_iam_member" "eso" {
  secret_id = google_secret_manager_secret.vllm_api_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = local.wi_principal["external-secrets"]
}
