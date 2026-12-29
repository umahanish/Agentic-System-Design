# Lab 8: a small, real slice of Phases 1 and 2 in your own sandbox project.
#
# Creates: one KMS key ring and key (CMEK, 90-day rotation), one Cloud Healthcare API dataset encrypted
# with that key, and one FHIR R4 store. No VM, cluster, database or load balancer. Load only the
# fictional patients from phase-3-gke-agent-runtime/data, and run `terraform destroy` the same day.

data "google_project" "this" {
  project_id = var.project_id
}

resource "google_project_service" "apis" {
  for_each = toset(["healthcare.googleapis.com", "cloudkms.googleapis.com"])

  service            = each.value
  disable_on_destroy = false
}

resource "google_kms_key_ring" "lab" {
  name     = "hc-lab-${var.run_id}"
  location = var.region

  depends_on = [google_project_service.apis]
}

resource "google_kms_crypto_key" "fhir" {
  name            = "fhir"
  key_ring        = google_kms_key_ring.lab.id
  purpose         = "ENCRYPT_DECRYPT"
  rotation_period = "7776000s" # 90 days, as in Phase 1

  # No prevent_destroy here, unlike Phase 1: teardown schedules the key version for destruction.
  destroy_scheduled_duration = "86400s" # one day, the shortest allowed
}

# The Healthcare API encrypts with our key through its service agent. Create the agent first with
# `gcloud beta services identity create --service=healthcare.googleapis.com` (LAB.md, step 3).
resource "google_kms_crypto_key_iam_member" "healthcare_agent" {
  crypto_key_id = google_kms_crypto_key.fhir.id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = "serviceAccount:service-${data.google_project.this.number}@gcp-sa-healthcare.iam.gserviceaccount.com"
}

resource "google_healthcare_dataset" "lab" {
  name      = "hc-lab-${var.run_id}"
  location  = var.region
  time_zone = "Asia/Qatar"

  encryption_spec {
    kms_key_name = google_kms_crypto_key.fhir.id
  }

  depends_on = [google_kms_crypto_key_iam_member.healthcare_agent]
}

resource "google_healthcare_fhir_store" "lab" {
  name    = "fhir-r4"
  dataset = google_healthcare_dataset.lab.id
  version = "R4"

  # Lab only: lets the loader keep the fictional ids (pt-1001). Phase 1 sets this to false.
  enable_update_create          = true
  disable_referential_integrity = false
  disable_resource_versioning   = false

  labels = { data_class = "synthetic" }
}

output "fhir_store" {
  description = "Pass to load_synthetic_fhir.py --fhir-store and to the FHIR_STORE variable."
  value       = google_healthcare_fhir_store.lab.id
}
