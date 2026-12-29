# Phase 5, step 2: Immutable compliance audit vault.
#
# Who read or changed which patient record, and when, is the question every privacy investigation
# starts with. Cloud Audit Logs answer it; this file makes sure they are complete, kept in Doha,
# encrypted with our key, readable only by auditors, and impossible to shorten or delete.

# Data Access audit logs are off by default. Turn them on for every service that touches PHI.
resource "google_folder_iam_audit_config" "phi_services" {
  for_each = toset([
    "healthcare.googleapis.com", "sqladmin.googleapis.com", "storage.googleapis.com",
    "redis.googleapis.com", "aiplatform.googleapis.com", "dlp.googleapis.com",
    "secretmanager.googleapis.com", "cloudkms.googleapis.com",
  ])

  folder  = var.folder_id
  service = each.value

  audit_log_config {
    log_type = "ADMIN_READ"
  }
  audit_log_config {
    log_type = "DATA_READ"
  }
  audit_log_config {
    log_type = "DATA_WRITE"
  }
}

data "google_logging_project_cmek_settings" "security" {
  project = var.security_project_id
}

resource "google_kms_crypto_key_iam_member" "logging_agent" {
  crypto_key_id = var.logging_kms_key
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = "serviceAccount:${data.google_logging_project_cmek_settings.security.service_account_id}"
}

resource "google_logging_project_bucket_config" "vault" {
  project        = var.security_project_id
  location       = var.region
  bucket_id      = "phi-audit-vault"
  description    = "Immutable audit trail for the healthcare folder"
  retention_days = var.retention_days
  locked         = var.lock_vault # set true in production, once retention_days is agreed

  cmek_settings {
    kms_key_name = var.logging_kms_key
  }

  depends_on = [google_kms_crypto_key_iam_member.logging_agent]
}

# Every audit log from every project in the folder, including projects created later.
resource "google_logging_folder_sink" "vault" {
  name             = "phi-audit-vault"
  folder           = var.folder_id
  include_children = true
  destination      = "logging.googleapis.com/${google_logging_project_bucket_config.vault.id}"
  filter           = "logName:\"cloudaudit.googleapis.com\" OR logName:\"accessapproval\" OR logName:\"access_transparency\""
}

resource "google_project_iam_member" "sink_writer" {
  project = var.security_project_id
  role    = "roles/logging.bucketWriter"
  member  = google_logging_folder_sink.vault.writer_identity
}

# Auditors read through a view; nobody gets write or delete on the bucket.
resource "google_logging_log_view" "auditors" {
  name        = "auditors"
  bucket      = google_logging_project_bucket_config.vault.id
  description = "Read-only view of the whole audit vault for compliance staff"
}

resource "google_project_iam_member" "auditors" {
  count   = var.auditor_group == "" ? 0 : 1
  project = var.security_project_id
  role    = "roles/logging.viewAccessor"
  member  = var.auditor_group

  condition {
    title      = "audit-vault-view-only"
    expression = "resource.name == \"${google_logging_log_view.auditors.id}\""
  }
}
