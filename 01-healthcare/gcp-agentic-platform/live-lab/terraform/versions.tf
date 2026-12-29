terraform {
  required_version = ">= 1.10"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.0"
    }
  }
  # Local state on purpose: one student, one sandbox project, nothing secret in it. Delete
  # terraform.tfstate after teardown.
}

provider "google" {
  project = var.project_id
  region  = var.region

  default_labels = {
    purpose    = "training-lab"
    data_class = "synthetic"
  }
}
