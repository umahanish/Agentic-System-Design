# Registry, model storage, secrets (steps 08 and 11).
resource "google_artifact_registry_repository" "images" {
  repository_id = var.name
  location      = var.region
  format        = "DOCKER"
  kms_key_name  = google_kms_crypto_key.platform.id

  docker_config {
    immutable_tags = true # a tag can never point at a different image later
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}

resource "google_artifact_registry_repository_iam_member" "nodes_pull" {
  repository = google_artifact_registry_repository.images.name
  location   = var.region
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${data.google_service_account.nodes.email}"
}

resource "google_storage_bucket" "models" {
  name                        = "${local.prefix}-models-${var.project_id}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = !local.prod

  versioning {
    enabled = true # every model version stays recoverable; the registry points at generations
  }

  encryption {
    default_kms_key_name = google_kms_crypto_key.platform.id
  }

  lifecycle_rule {
    condition {
      days_since_noncurrent_time = 90
    }
    action {
      type = "Delete"
    }
  }

  logging {
    log_bucket        = google_storage_bucket.access_logs.name
    log_object_prefix = "models"
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}

# Usage logs: who read or changed which object, and when, in a bucket of their own so nobody who can
# change the models bucket can also erase its trail. Cloud Storage writes them as the
# cloud-storage-analytics@google.com group, which needs to create objects here and nothing else.
resource "google_storage_bucket" "access_logs" {
  name                        = "${local.prefix}-access-logs-${var.project_id}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = !local.prod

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

# The secret exists here; its value never does. Add it from your terminal so it never lands in state:
#   printf '%s' "$(openssl rand -hex 32)" | gcloud secrets versions add <secret_id> --data-file=-
resource "google_secret_manager_secret" "vllm_api_key" {
  secret_id = "${local.prefix}-vllm-api-key"
  replication {
    user_managed {
      replicas {
        location = var.region # stays in the region you chose for residency
      }
    }
  }
  depends_on = [google_project_service.apis]
}
