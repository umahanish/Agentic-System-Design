terraform {
  required_version = ">= 1.10"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.0"
    }
  }

  # Partial backend: a CMEK-encrypted, versioned GCS bucket in me-central1 that only the pipeline's
  # service account can write. Pass it with `terraform init -backend-config=backend.hcl`.
  backend "gcs" {}
}

provider "google" {
  region = var.region

  default_labels = {
    workload    = "healthcare-agents"
    environment = var.environment
    data_class  = "phi"
    managed_by  = "terraform"
  }
}
