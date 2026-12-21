terraform {
  required_version = ">= 1.10"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.0"
    }
  }

  # Partial backend: the bucket comes from `terraform init -backend-config=backend.hcl`.
  backend "gcs" {}
}
