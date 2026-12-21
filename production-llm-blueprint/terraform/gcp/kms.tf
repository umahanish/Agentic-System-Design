# Step 08: one key ring, one key, used for etcd secrets, images and model weights.
resource "google_kms_key_ring" "main" {
  name       = local.prefix
  location   = var.region
  depends_on = [google_project_service.apis]
}

resource "google_kms_crypto_key" "platform" {
  name            = "platform"
  key_ring        = google_kms_key_ring.main.id
  rotation_period = "7776000s" # 90 days
  lifecycle {
    prevent_destroy = false # set true in prod: a destroyed key makes its data unreadable for ever
  }
}

data "google_storage_project_service_account" "gcs" {}

locals {
  # Google's own service agents encrypt and decrypt with our key on our behalf.
  kms_users = {
    gke = "serviceAccount:service-${data.google_project.current.number}@container-engine-robot.iam.gserviceaccount.com"
    ar  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-artifactregistry.iam.gserviceaccount.com"
    gcs = "serviceAccount:${data.google_storage_project_service_account.gcs.email_address}"
  }
}

resource "google_kms_crypto_key_iam_member" "service_agents" {
  for_each      = local.kms_users
  crypto_key_id = google_kms_crypto_key.platform.id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = each.value
  depends_on    = [google_project_service.apis]
}
