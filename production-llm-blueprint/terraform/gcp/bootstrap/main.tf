# Step 03: run once, from your own terminal (gcloud auth application-default login first). It makes:
#   1. a GCS bucket for Terraform state (versioned, private)
#   2. a Workload Identity pool that trusts GitHub's OIDC tokens from one repository only
#   3. two service accounts: "plan" for pull requests and "apply" for the protected environment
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

# Usage logs: who read or changed which object, and when, in a bucket of their own so nobody who can
# change the state bucket can also erase its trail. Cloud Storage writes them as the
# cloud-storage-analytics@google.com group, which needs to create objects here and nothing else.
resource "google_storage_bucket" "access_logs" {
  name                        = "${var.name}-tfstate-logs-${var.project_id}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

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
# private GKE cluster needs, GKE, the node and workload service accounts (and running node pools as one),
# the Model Armor template, Secret Manager, turning on APIs, and the bucket. Project IAM is below.
locals {
  apply_roles = toset([
    "roles/artifactregistry.admin",
    "roles/cloudkms.admin",
    "roles/compute.networkAdmin",
    "roles/compute.securityAdmin",
    "roles/container.admin",
    "roles/iam.serviceAccountAdmin",
    "roles/iam.serviceAccountUser",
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

# The main root grants project roles to the node and workload identities, so apply may change project
# IAM, but an IAM condition limits it to these six roles. It cannot grant Owner or Editor, to itself
# or anyone. Add a role here when the main root starts granting a new one.
locals {
  grantable_project_roles = [
    "roles/aiplatform.user",
    "roles/logging.logWriter",
    "roles/modelarmor.user",
    "roles/monitoring.metricWriter",
    "roles/monitoring.viewer",
    "roles/stackdriver.resourceMetadata.writer",
  ]
}

resource "google_project_iam_member" "apply_project_iam" {
  project = var.project_id
  role    = "roles/resourcemanager.projectIamAdmin"
  member  = "serviceAccount:${google_service_account.github["apply"].email}"

  condition {
    title       = "only-workload-roles"
    description = "May grant or revoke only the roles the blueprint gives its nodes and workloads"
    expression  = "api.getAttribute('iam.googleapis.com/modifiedGrantsByRole', []).hasOnly(${jsonencode(local.grantable_project_roles)})"
  }
}

output "state_bucket" {
  value = google_storage_bucket.state.name
}

output "github_settings" {
  description = "GitHub variables: GCP_WIF_PROVIDER, GCP_PLAN_SA, GCP_APPLY_SA"
  value = {
    GCP_WIF_PROVIDER = google_iam_workload_identity_pool_provider.github.name
    GCP_PLAN_SA      = google_service_account.github["plan"].email
    GCP_APPLY_SA     = google_service_account.github["apply"].email
  }
}
