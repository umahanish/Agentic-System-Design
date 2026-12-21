data "google_project" "current" {
  project_id = var.project_id
}

locals {
  prefix = "${var.name}-${var.environment}"
  prod   = var.environment == "prod"

  # The access-log bucket that terraform/gcp/bootstrap creates (same name formula).
  log_bucket = "${var.name}-tfstate-logs-${var.project_id}"

  labels = {
    project     = var.name
    environment = var.environment
    owner       = var.owner
    managed_by  = "terraform"
    blueprint   = "production-llm-blueprint"
  }

  # Workload Identity Federation for GKE: a Kubernetes service account is an IAM principal by itself.
  wi_pool = "${var.project_id}.svc.id.goog"
  wi_principal = {
    for k, v in {
      agent            = { ns = var.agent_namespace, sa = "agent" }
      vllm             = { ns = var.model_namespace, sa = "vllm" }
      external-secrets = { ns = "external-secrets", sa = "external-secrets" }
    } : k => "principal://iam.googleapis.com/projects/${data.google_project.current.number}/locations/global/workloadIdentityPools/${local.wi_pool}/subject/ns/${v.ns}/sa/${v.sa}"
  }

  services = [
    "container.googleapis.com",
    "artifactregistry.googleapis.com",
    "cloudkms.googleapis.com",
    "secretmanager.googleapis.com",
    "aiplatform.googleapis.com",
    "modelarmor.googleapis.com",
    "billingbudgets.googleapis.com",
  ]
}

resource "google_project_service" "apis" {
  for_each           = toset(local.services)
  service            = each.value
  disable_on_destroy = false
}
