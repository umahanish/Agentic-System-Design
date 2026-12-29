# Added after the Doha check: Apigee in me-central1, with data residency in Qatar.
#
# Google's Apigee locations page lists Doha (me-central1) as a runtime region and an analytics region,
# and lists a Qatar control plane jurisdiction ("qa", single region me-central1, endpoint
# qa-apigee.googleapis.com). With data residency, API proxies, products, apps and the API consumer
# data that Apigee stores stay in Qatar, not only the runtime that carries traffic.
#
# Off by default (var.create_apigee): Apigee is billed, and a project holds one organization.
# Provision the organization once with a person watching; then manage proxies from a pipeline.

resource "google_apigee_organization" "hc" {
  count = var.create_apigee ? 1 : 0

  project_id                 = var.project_id
  display_name               = "healthcare-agents"
  description                = "Healthcare agent APIs, data kept in Qatar"
  billing_type               = "PAYG"
  runtime_type               = "CLOUD"
  disable_vpc_peering        = true # Private Service Connect to the backends, no VPC peering
  analytics_region           = "me-central1"
  api_consumer_data_location = "me-central1"

  api_consumer_data_encryption_key_name = var.apigee_consumer_data_key
  control_plane_encryption_key_name     = var.apigee_control_plane_key
  runtime_database_encryption_key_name  = var.apigee_runtime_key
}

resource "google_apigee_instance" "doha" {
  count = var.create_apigee ? 1 : 0

  name                     = "doha"
  location                 = "me-central1"
  org_id                   = google_apigee_organization.hc[0].id
  disk_encryption_key_name = var.apigee_runtime_key
  consumer_accept_list     = [var.project_id] # only this project's load balancer may connect
}
