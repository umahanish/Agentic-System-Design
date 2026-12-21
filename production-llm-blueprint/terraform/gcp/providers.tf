provider "google" {
  project = var.project_id
  region  = var.region

  # Every resource that supports labels gets these, so cost reports and clean-up scripts can find them.
  default_labels = local.labels
}
