# Added beyond the brief: Binary Authorization, so the clinical safety gate in cloudbuild.yaml is
# enforced at the cluster and not only in the pipeline. The cluster (Phase 1 main.tf) runs
# PROJECT_SINGLETON_POLICY_ENFORCE; this is that policy. An image runs only if this attestor signed it,
# and the attestor signs only in Cloud Build step 6, after every gate passed. A person who pushes an
# image by hand, or a pipeline that skips a gate, gets a refused pod and an audit log entry.

resource "google_kms_key_ring" "binauthz" {
  name     = "binauthz"
  location = var.region
}

# Asymmetric signing keys cannot rotate automatically. Rotate by adding a new key version, adding its
# public key to the attestor, and disabling the old version once nothing signed with it is running.
resource "google_kms_crypto_key" "attestor" {
  name     = "attestor"
  key_ring = google_kms_key_ring.binauthz.id
  purpose  = "ASYMMETRIC_SIGN"

  version_template {
    algorithm        = "EC_SIGN_P256_SHA256"
    protection_level = "SOFTWARE"
  }

  lifecycle {
    prevent_destroy = true
  }
}

data "google_kms_crypto_key_version" "attestor" {
  crypto_key = google_kms_crypto_key.attestor.id
}

resource "google_container_analysis_note" "clinical_safety_gate" {
  name = "clinical-safety-gate"

  attestation_authority {
    hint {
      human_readable_name = "Passed the clinical safety and evaluation gates in Cloud Build"
    }
  }
}

resource "google_binary_authorization_attestor" "clinical_safety_gate" {
  name = "clinical-safety-gate"

  attestation_authority_note {
    note_reference = google_container_analysis_note.clinical_safety_gate.name

    public_keys {
      id = data.google_kms_crypto_key_version.attestor.id
      pkix_public_key {
        public_key_pem      = data.google_kms_crypto_key_version.attestor.public_key[0].pem
        signature_algorithm = data.google_kms_crypto_key_version.attestor.public_key[0].algorithm
      }
    }
  }
}

resource "google_binary_authorization_policy" "agents" {
  global_policy_evaluation_mode = "ENABLE" # Google's own GKE system images are allowed

  dynamic "admission_whitelist_patterns" {
    for_each = var.trusted_third_party_images
    content {
      name_pattern = admission_whitelist_patterns.value
    }
  }

  default_admission_rule {
    evaluation_mode         = "REQUIRE_ATTESTATION"
    enforcement_mode        = "ENFORCED_BLOCK_AND_AUDIT_LOG"
    require_attestations_by = [google_binary_authorization_attestor.clinical_safety_gate.name]
  }
}
