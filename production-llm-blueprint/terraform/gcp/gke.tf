# Step 05: the Kubernetes cluster. Regional (three zones), private nodes, Dataplane V2 for network
# policy, Workload Identity Federation, Binary Authorization, and secrets encrypted with our key.

# Nodes run as their own service account with only the rights nodes need (not the default compute SA).
resource "google_service_account" "nodes" {
  account_id   = "${var.name}-${var.environment}-nodes"
  display_name = "GKE nodes for ${local.prefix}"
}

resource "google_project_iam_member" "nodes" {
  for_each = toset([
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/monitoring.viewer",
    "roles/stackdriver.resourceMetadata.writer",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.nodes.email}"
}

resource "google_container_cluster" "main" {
  name     = local.prefix
  location = var.region # regional: control plane and nodes in three zones

  network         = google_compute_network.main.id
  subnetwork      = google_compute_subnetwork.nodes.id
  networking_mode = "VPC_NATIVE"
  ip_allocation_policy {
    cluster_secondary_range_name  = "pods"
    services_secondary_range_name = "services"
  }

  # We manage node pools ourselves (below), so the cluster starts with no default pool. This needs
  # GKE 1.36.4 or later, which the REGULAR channel gives; on older versions use
  # remove_default_node_pool = true with initial_node_count = 1. The node_config here is the baseline
  # for any node GKE creates outside our pools.
  initial_node_count = 0
  node_config {
    service_account = google_service_account.nodes.email
    oauth_scopes    = ["https://www.googleapis.com/auth/cloud-platform"]
    workload_metadata_config {
      mode = "GKE_METADATA"
    }
    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }
  resource_labels = local.labels

  # No client certificates: people and pipelines sign in with IAM only.
  master_auth {
    client_certificate_config {
      issue_client_certificate = false
    }
  }

  release_channel {
    channel = "REGULAR" # GKE picks and patches the version; check the release notes before minor upgrades
  }

  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = length(var.api_authorized_cidrs) == 0
  }
  master_authorized_networks_config {
    dynamic "cidr_blocks" {
      for_each = var.api_authorized_cidrs
      content {
        cidr_block   = cidr_blocks.value
        display_name = "admin-${cidr_blocks.key}"
      }
    }
  }

  workload_identity_config {
    workload_pool = local.wi_pool
  }

  datapath_provider           = "ADVANCED_DATAPATH" # Dataplane V2 enforces NetworkPolicy (step 08)
  enable_shielded_nodes       = true
  enable_intranode_visibility = true # pod-to-pod traffic on one node shows in flow logs too

  database_encryption {
    state    = "ENCRYPTED"
    key_name = google_kms_crypto_key.platform.id
  }

  # Only images that carry a valid attestation may run (step 08). Start in dry run if you need to.
  binary_authorization {
    evaluation_mode = "PROJECT_SINGLETON_POLICY_ENFORCE"
  }

  gateway_api_config {
    channel = "CHANNEL_STANDARD"
  }

  addons_config {
    gcs_fuse_csi_driver_config {
      enabled = true # vLLM can mount model weights straight from the bucket (step 09)
    }
  }

  logging_config {
    enable_components = ["SYSTEM_COMPONENTS", "WORKLOADS", "APISERVER"]
  }
  monitoring_config {
    enable_components = ["SYSTEM_COMPONENTS"]
    managed_prometheus {
      enabled = true
    }
  }

  cost_management_config {
    enabled = true
  }

  # Protects production from a stray `terraform destroy`. The teardown steps (step 16) set it to false.
  deletion_protection = local.prod

  depends_on = [google_project_service.apis, google_kms_crypto_key_iam_member.service_agents]
}

locals {
  node_scopes = ["https://www.googleapis.com/auth/cloud-platform"] # rights come from IAM, not scopes
}

resource "google_container_node_pool" "cpu" {
  name     = "cpu"
  cluster  = google_container_cluster.main.id
  location = var.region

  autoscaling {
    total_min_node_count = local.prod ? 3 : 1
    total_max_node_count = local.prod ? 30 : 6
  }

  management {
    auto_repair  = true
    auto_upgrade = true
  }

  upgrade_settings {
    max_surge       = 1
    max_unavailable = 0
  }

  node_config {
    machine_type    = var.cpu_machine_type
    service_account = google_service_account.nodes.email
    oauth_scopes    = local.node_scopes
    labels          = { workload = "cpu" }

    workload_metadata_config {
      mode = "GKE_METADATA" # pods see only their own identity, never the node's
    }
    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }
}

# GPU pool for the self-hosted model. GKE installs the driver and taints the nodes nvidia.com/gpu.
resource "google_container_node_pool" "gpu" {
  name           = "gpu"
  cluster        = google_container_cluster.main.id
  location       = var.region
  node_locations = length(var.gpu_zones) > 0 ? var.gpu_zones : null

  autoscaling {
    min_node_count = local.prod ? 1 : 0 # dev scales to zero: no GPU bill while nobody uses it
    max_node_count = var.gpu_max_nodes_per_zone
  }

  management {
    auto_repair  = true
    auto_upgrade = true
  }

  node_config {
    machine_type    = var.gpu_machine_type
    service_account = google_service_account.nodes.email
    oauth_scopes    = local.node_scopes
    labels          = { workload = "gpu" }

    guest_accelerator {
      type  = var.gpu_accelerator_type
      count = 1
      gpu_driver_installation_config {
        gpu_driver_version = "LATEST"
      }
    }

    workload_metadata_config {
      mode = "GKE_METADATA"
    }
    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }
}
