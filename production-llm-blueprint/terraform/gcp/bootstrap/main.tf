# Step 03: run once, from your own terminal (gcloud auth application-default login first). It makes:
#   1. a GCS bucket for Terraform state (versioned, private, with access logs)
#   2. a Workload Identity pool that trusts GitHub's OIDC tokens from one repository only
#   3. two service accounts: "plan" for pull requests and "apply" for the protected environment
#   4. the project-level roles of the GKE nodes and the agent, so the pipeline never changes project IAM
terraform {
  required_version = ">= 1.10"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

variable "project_id" {
  type = string
}

variable "region" {
  type = string
}

variable "name" {
  type    = string
  default = "brightly-llm"
}

variable "github_repository" {
  description = "owner/repo that may deploy"
  type        = string
}

variable "apply_environment" {
  type    = string
  default = "production"
}

variable "environments" {
  description = "One node service account per environment the main root deploys (its environment variable)."
  type        = list(string)
  default     = ["dev"]
}

variable "agent_namespace" {
  description = "Must match agent_namespace in the main root."
  type        = string
  default     = "agent-banking"
}

data "google_project" "current" {}

resource "google_project_service" "apis" {
  for_each           = toset(["iam.googleapis.com", "iamcredentials.googleapis.com", "sts.googleapis.com", "storage.googleapis.com"])
  service            = each.value
  disable_on_destroy = false
}

resource "google_storage_bucket" "state" {
  name                        = "${var.name}-tfstate-${var.project_id}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  versioning {
    enabled = true
  }
  logging {
    log_bucket        = google_storage_bucket.access_logs.name
    log_object_prefix = "tfstate"
  }
  lifecycle {
    prevent_destroy = true # losing state means Terraform forgets what it built
  }
}

# The project's usage-log bucket: who read or changed which object, and when, for the state bucket here
# and the models bucket of every environment. Nobody who can change those buckets can erase their trail
# here. Cloud Storage writes the logs as the cloud-storage-analytics@google.com group, which may only
# create objects. As the last bucket in the chain it also logs its own access, and versioning keeps any
# log that someone overwrites or deletes.
locals {
  log_bucket = "${var.name}-tfstate-logs-${var.project_id}"
}

resource "google_storage_bucket" "access_logs" {
  name                        = local.log_bucket
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  logging {
    log_bucket        = local.log_bucket
    log_object_prefix = "access-logs"
  }

  versioning {
    enabled = true # a deleted or overwritten log stays recoverable until the lifecycle rule removes it
  }

  lifecycle_rule {
    condition {
      age = 365
    }
    action {
      type = "Delete"
    }
  }

  lifecycle_rule {
    condition {
      days_since_noncurrent_time = 30
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_storage_bucket_iam_member" "access_logs_writer" {
  bucket = google_storage_bucket.access_logs.name
  role   = "roles/storage.objectCreator"
  member = "group:cloud-storage-analytics@google.com"
}

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github"
  display_name              = "GitHub Actions"
  depends_on                = [google_project_service.apis]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-oidc"
  display_name                       = "GitHub OIDC"
  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
  }
  # Tokens from any other repository are refused before any role is even considered.
  attribute_condition = "assertion.repository == '${var.github_repository}'"
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account" "github" {
  for_each     = toset(["plan", "apply"])
  account_id   = "${var.name}-gh-${each.key}"
  display_name = "GitHub Actions ${each.key}"
}

locals {
  pool = "principal://iam.googleapis.com/projects/${data.google_project.current.number}/locations/global/workloadIdentityPools/${google_iam_workload_identity_pool.github.workload_identity_pool_id}"
  subjects = {
    plan  = "${local.pool}/subject/repo:${var.github_repository}:pull_request"
    apply = "${local.pool}/subject/repo:${var.github_repository}:environment:${var.apply_environment}"
  }
}

resource "google_service_account_iam_member" "github" {
  for_each           = local.subjects
  service_account_id = google_service_account.github[each.key].name
  role               = "roles/iam.workloadIdentityUser"
  member             = each.value
}

resource "google_storage_bucket_iam_member" "state" {
  for_each = google_service_account.github
  bucket   = google_storage_bucket.state.name
  role     = "roles/storage.objectUser" # read and write state objects, no IAM changes
  member   = "serviceAccount:${each.value.email}"
}

resource "google_project_iam_member" "plan_viewer" {
  project = var.project_id
  role    = "roles/viewer"
  member  = "serviceAccount:${google_service_account.github["plan"].email}"
}

# The apply identity gets only the roles the main root (terraform/gcp) needs, not Owner.
# Add a role here when you add a resource type there. The budget is the exception: it lives on the
# billing account, so a billing admin grants roles/billing.costsManager there (or set billing_account = "").
# What each role covers: Artifact Registry, Cloud KMS, VPC with router and NAT, the firewall rules a
# private GKE cluster needs, GKE, the Model Armor template, Secret Manager, turning on APIs, and the
# bucket. No project IAM and no service account rights: see below.
locals {
  apply_roles = toset([
    "roles/artifactregistry.admin",
    "roles/cloudkms.admin",
    "roles/compute.networkAdmin",
    "roles/compute.securityAdmin",
    "roles/container.admin",
    "roles/modelarmor.admin",
    "roles/secretmanager.admin",
    "roles/serviceusage.serviceUsageAdmin",
    "roles/storage.admin",
  ])
}

resource "google_project_iam_member" "apply" {
  for_each = local.apply_roles
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.github["apply"].email}"
}

# Project-level roles are granted here, by a person, once. The main root grants roles only on its own
# resources (bucket, secret, key, registry), so the apply identity needs no project IAM rights at all.
resource "google_service_account" "nodes" {
  for_each     = toset(var.environments)
  account_id   = "${var.name}-${each.key}-nodes"
  display_name = "GKE nodes for ${var.name}-${each.key}"
}

locals {
  node_roles = [
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/monitoring.viewer",
    "roles/stackdriver.resourceMetadata.writer",
  ]
}

# Workload Identity Federation for GKE: the agent's Kubernetes service account is itself the principal.
locals {
  node_grants     = { for pair in setproduct(var.environments, local.node_roles) : "${pair[0]} ${pair[1]}" => pair }
  agent_principal = "principal://iam.googleapis.com/projects/${data.google_project.current.number}/locations/global/workloadIdentityPools/${var.project_id}.svc.id.goog/subject/ns/${var.agent_namespace}/sa/agent"
}

resource "google_project_iam_member" "nodes" {
  for_each = local.node_grants
  project  = var.project_id
  role     = each.value[1]
  member   = "serviceAccount:${google_service_account.nodes[each.value[0]].email}"
}

# Apply may run node pools as the node service account, and as no other account.
resource "google_service_account_iam_member" "apply_uses_nodes" {
  for_each           = google_service_account.nodes
  service_account_id = each.value.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.github["apply"].email}"
}

resource "google_project_iam_member" "agent" {
  for_each = toset(["roles/aiplatform.user", "roles/modelarmor.user"]) # Claude on the Gemini platform; Model Armor
  project  = var.project_id
  role     = each.value
  member   = local.agent_principal
}

output "state_bucket" {
  value = google_storage_bucket.state.name
}

output "node_service_accounts" {
  value = { for env, sa in google_service_account.nodes : env => sa.email }
}

output "github_settings" {
  description = "GitHub variables: GCP_WIF_PROVIDER, GCP_PLAN_SA, GCP_APPLY_SA"
  value = {
    GCP_WIF_PROVIDER = google_iam_workload_identity_pool_provider.github.name
    GCP_PLAN_SA      = google_service_account.github["plan"].email
    GCP_APPLY_SA     = google_service_account.github["apply"].email
  }
}
