# A. Core infrastructure (main.tf)
#
# One Terraform root for the platform's foundation, in the order the guide builds it:
#   Phase 1  landing zone, networking and encryption   (steps 1.1, 1.2, 1.3)
#   Phase 2  managed PHI data stores                    (steps 2.1, 2.2, 2.3, 2.4)
#   Phase 3  the regional GKE cluster and its identities (step 3.1)
# Cloud Armor (phase 4) and the audit vault and alerts (phase 5) are separate roots, so a WAF rule
# change never plans against the databases.
#
# Secure by default: no public IP on any data service, every store encrypted with our own key (CMEK),
# Google APIs reached only through Private Service Connect inside a VPC Service Controls perimeter,
# least-privilege service accounts, no service account keys, and pinned provider versions.

locals {
  prod   = var.environment == "prod"
  prefix = "${var.prefix}-${var.environment == "prod" ? "p" : "n"}"
  zones  = ["${var.region}-a", "${var.region}-b", "${var.region}-c"]

  projects = {
    network  = "${local.prefix}-net"  # Shared VPC host: subnets, NAT, DNS, PSC, VPN
    security = "${local.prefix}-sec"  # KMS keys, Secret Manager, Sensitive Data Protection templates
    data     = "${local.prefix}-phi"  # FHIR store, Cloud SQL, Memorystore, buckets: PHI lives only here
    app      = "${local.prefix}-apps" # GKE, Artifact Registry, Pub/Sub, Agent Platform calls
  }

  apis = {
    network  = ["compute.googleapis.com", "dns.googleapis.com", "servicenetworking.googleapis.com"]
    security = ["cloudkms.googleapis.com", "secretmanager.googleapis.com", "dlp.googleapis.com"]
    data = ["healthcare.googleapis.com", "sqladmin.googleapis.com", "redis.googleapis.com",
    "storage.googleapis.com", "pubsub.googleapis.com", "compute.googleapis.com", "servicenetworking.googleapis.com"]
    app = ["container.googleapis.com", "artifactregistry.googleapis.com", "aiplatform.googleapis.com",
      "pubsub.googleapis.com", "compute.googleapis.com", "binaryauthorization.googleapis.com",
      "containeranalysis.googleapis.com", "cloudbuild.googleapis.com", "clouddeploy.googleapis.com",
    "dlp.googleapis.com", "monitoring.googleapis.com", "logging.googleapis.com", "storage.googleapis.com"]
  }

  # Services inside the VPC Service Controls perimeter. Data can only move between these projects.
  restricted_services = [
    "healthcare.googleapis.com", "sqladmin.googleapis.com", "redis.googleapis.com",
    "storage.googleapis.com", "pubsub.googleapis.com", "cloudkms.googleapis.com",
    "secretmanager.googleapis.com", "dlp.googleapis.com", "aiplatform.googleapis.com",
    "container.googleapis.com", "artifactregistry.googleapis.com", "logging.googleapis.com",
    "monitoring.googleapis.com", "cloudbuild.googleapis.com",
  ]

  cidr = {
    edge  = "10.10.0.0/24"  # tier 1: Apigee PSC endpoint and regional proxies
    proxy = "10.10.1.0/24"  # proxy-only subnet for internal Application Load Balancers
    app   = "10.20.0.0/20"  # tier 2: GKE nodes
    pods  = "10.64.0.0/14"  # GKE pods (secondary range)
    svcs  = "10.68.0.0/20"  # GKE services (secondary range)
    data  = "10.30.0.0/24"  # tier 3: PHI data subnet, no internet route
    psa   = "10.40.0.0/16"  # Private Service Access range for Cloud SQL and Memorystore
    psc   = "10.50.0.1"     # Private Service Connect endpoint for Google APIs
    gke   = "172.16.0.0/28" # GKE control plane
    vsrch = "10.20.32.0/24" # reserved for the Vector Search index endpoint
  }

  health_check_ranges = ["35.191.0.0/16", "130.211.0.0/22"] # Google load balancer health checkers
}

# ==================================================================================================
# PHASE 1, STEP 1: Dedicated folder and project hierarchy
# ==================================================================================================

resource "google_folder" "healthcare" {
  display_name        = "${var.prefix}-healthcare-${var.environment}"
  parent              = "organizations/${var.org_id}"
  deletion_protection = local.prod
}

resource "google_project" "this" {
  for_each = local.projects

  name                = each.value
  project_id          = each.value
  folder_id           = google_folder.healthcare.folder_id
  billing_account     = var.billing_account
  auto_create_network = false # no default network with its open firewall rules
  deletion_policy     = local.prod ? "PREVENT" : "DELETE"
  labels              = { tier = each.key }
}

resource "google_project_service" "apis" {
  for_each = merge([for p, list in local.apis : { for api in list : "${p}/${api}" => { project = p, api = api } }]...)

  project            = google_project.this[each.value.project].project_id
  service            = each.value.api
  disable_on_destroy = false
}

# Guardrails that hold even if someone clicks in the console. They apply to everything in the folder.
resource "google_org_policy_policy" "boolean" {
  for_each = toset([
    "iam.disableServiceAccountKeyCreation",            # Workload Identity only, never key files
    "sql.restrictPublicIp",                            # Cloud SQL can never get a public IP
    "storage.uniformBucketLevelAccess",                # no object ACLs
    "storage.publicAccessPrevention",                  # no public buckets
    "compute.requireOsLogin",                          # if a VM ever exists, IAM controls SSH
    "compute.skipDefaultNetworkCreation",              # no default network in new projects
    "iam.automaticIamGrantsForDefaultServiceAccounts", # default service accounts get no Editor role
  ])

  name   = "${google_folder.healthcare.name}/policies/${each.value}"
  parent = google_folder.healthcare.name

  spec {
    rules {
      enforce = "TRUE"
    }
  }
}

# No VM in the folder may have an external IP (the diagram's bastion host is replaced by IAP).
resource "google_org_policy_policy" "no_external_ip" {
  name   = "${google_folder.healthcare.name}/policies/compute.vmExternalIpAccess"
  parent = google_folder.healthcare.name

  spec {
    rules {
      deny_all = "TRUE"
    }
  }
}

# Data residency: resources in this folder may only be created in Doha (global resources such as
# Cloud Armor policies and IAM are not regional and are not blocked). Add var.dr_region only after
# the cross-border review in Phase 6.
resource "google_org_policy_policy" "resource_locations" {
  name   = "${google_folder.healthcare.name}/policies/gcp.resourceLocations"
  parent = google_folder.healthcare.name

  spec {
    rules {
      values {
        allowed_values = concat(["in:${var.region}-locations"], var.dr_region == "" ? [] : ["in:${var.dr_region}-locations"])
      }
    }
  }
}

# ==================================================================================================
# PHASE 1, STEP 2: Three-tier Shared VPC and Private Service Connect
# ==================================================================================================

resource "google_compute_network" "shared" {
  project                         = google_project.this["network"].project_id
  name                            = "${local.prefix}-vpc"
  auto_create_subnetworks         = false
  routing_mode                    = "REGIONAL"
  delete_default_routes_on_create = true # we add only the routes we need (see below)

  depends_on = [google_project_service.apis]
}

# The only default route goes to the internet gateway for the NAT'd app tier; the data tier has no
# NAT and its firewall denies all egress, so "no internet route" holds in practice.
resource "google_compute_route" "egress_internet" {
  project          = google_project.this["network"].project_id
  name             = "${local.prefix}-egress-nat"
  network          = google_compute_network.shared.id
  dest_range       = "0.0.0.0/0"
  next_hop_gateway = "default-internet-gateway"
  priority         = 1000
  tags             = ["egress-nat"]
}

resource "google_compute_subnetwork" "edge" {
  project                  = google_project.this["network"].project_id
  name                     = "${local.prefix}-edge"
  region                   = var.region
  network                  = google_compute_network.shared.id
  ip_cidr_range            = local.cidr.edge
  private_ip_google_access = true

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5
    metadata             = "INCLUDE_ALL_METADATA"
  }
}

# Proxy-only subnets carry no VM traffic and do not support flow logs; the load balancer logs instead.
resource "google_compute_subnetwork" "proxy_only" { # NOSONAR: flow logs are not supported here
  project       = google_project.this["network"].project_id
  name          = "${local.prefix}-proxy-only"
  region        = var.region
  network       = google_compute_network.shared.id
  ip_cidr_range = local.cidr.proxy
  purpose       = "REGIONAL_MANAGED_PROXY"
  role          = "ACTIVE"
}

resource "google_compute_subnetwork" "app" {
  project                  = google_project.this["network"].project_id
  name                     = "${local.prefix}-app"
  region                   = var.region
  network                  = google_compute_network.shared.id
  ip_cidr_range            = local.cidr.app
  private_ip_google_access = true

  secondary_ip_range {
    range_name    = "pods"
    ip_cidr_range = local.cidr.pods
  }
  secondary_ip_range {
    range_name    = "services"
    ip_cidr_range = local.cidr.svcs
  }

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5
    metadata             = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_subnetwork" "data" {
  project                  = google_project.this["network"].project_id
  name                     = "${local.prefix}-phi-data"
  region                   = var.region
  network                  = google_compute_network.shared.id
  ip_cidr_range            = local.cidr.data
  private_ip_google_access = true

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 1.0 # every flow in and out of the PHI tier is logged
    metadata             = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_shared_vpc_host_project" "host" {
  project = google_project.this["network"].project_id
}

resource "google_compute_shared_vpc_service_project" "service" {
  for_each = toset(["app", "data"])

  host_project    = google_compute_shared_vpc_host_project.host.project
  service_project = google_project.this[each.key].project_id
}

# Firewall: deny everything, then open only what each tier needs.
resource "google_compute_firewall" "deny_all_ingress" {
  project   = google_project.this["network"].project_id
  name      = "${local.prefix}-deny-all-ingress"
  network   = google_compute_network.shared.id
  direction = "INGRESS"
  priority  = 65534

  deny {
    protocol = "all"
  }
  source_ranges = ["0.0.0.0/0"]

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_firewall" "deny_all_egress" {
  project            = google_project.this["network"].project_id
  name               = "${local.prefix}-deny-all-egress"
  network            = google_compute_network.shared.id
  direction          = "EGRESS"
  priority           = 65534
  destination_ranges = ["0.0.0.0/0"]

  deny {
    protocol = "all"
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_firewall" "allow_internal_egress" {
  project            = google_project.this["network"].project_id
  name               = "${local.prefix}-allow-internal-egress"
  network            = google_compute_network.shared.id
  direction          = "EGRESS"
  priority           = 1000
  destination_ranges = [local.cidr.edge, local.cidr.app, local.cidr.pods, local.cidr.svcs, local.cidr.data, local.cidr.psa, "${local.cidr.psc}/32", local.cidr.gke]

  allow {
    protocol = "tcp"
  }
  allow {
    protocol = "udp"
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_firewall" "allow_lb_health_checks" {
  project       = google_project.this["network"].project_id
  name          = "${local.prefix}-allow-lb-health-checks"
  network       = google_compute_network.shared.id
  direction     = "INGRESS"
  priority      = 1000
  source_ranges = local.health_check_ranges
  target_tags   = ["gke-app"]

  allow {
    protocol = "tcp"
    ports    = ["8080", "10256"]
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_firewall" "allow_app_internal" {
  project       = google_project.this["network"].project_id
  name          = "${local.prefix}-allow-app-internal"
  network       = google_compute_network.shared.id
  direction     = "INGRESS"
  priority      = 1000
  source_ranges = [local.cidr.app, local.cidr.pods, local.cidr.proxy, local.cidr.edge, local.cidr.gke]
  target_tags   = ["gke-app"]

  allow {
    protocol = "tcp"
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

# Cloud NAT for the app tier only (image pulls are from Artifact Registry over PSC, so NAT is for the
# few approved outside endpoints, for example a payer API). The PHI data subnet is not in the NAT.
resource "google_compute_router" "nat" {
  project = google_project.this["network"].project_id
  name    = "${local.prefix}-nat-router"
  region  = var.region
  network = google_compute_network.shared.id
}

resource "google_compute_router_nat" "app" {
  project                            = google_project.this["network"].project_id
  name                               = "${local.prefix}-app-nat"
  router                             = google_compute_router.nat.name
  region                             = var.region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "LIST_OF_SUBNETWORKS"

  subnetwork {
    name                    = google_compute_subnetwork.app.id
    source_ip_ranges_to_nat = ["ALL_IP_RANGES"]
  }

  log_config {
    enable = true
    filter = "ALL"
  }
}

# Private Service Access: Cloud SQL and Memorystore get private IPs from this range, nothing public.
resource "google_compute_global_address" "psa" {
  project       = google_project.this["network"].project_id
  name          = "${local.prefix}-psa"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  address       = split("/", local.cidr.psa)[0]
  prefix_length = tonumber(split("/", local.cidr.psa)[1])
  network       = google_compute_network.shared.id
}

resource "google_service_networking_connection" "psa" {
  network                 = google_compute_network.shared.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.psa.name]
}

# Private Service Connect endpoint for Google APIs. "vpc-sc" exposes only the APIs VPC Service
# Controls supports, so a pod cannot reach a Google API outside the perimeter.
resource "google_compute_global_address" "psc_apis" {
  project      = google_project.this["network"].project_id
  name         = "${local.prefix}psc"
  purpose      = "PRIVATE_SERVICE_CONNECT"
  address_type = "INTERNAL"
  address      = local.cidr.psc
  network      = google_compute_network.shared.id
}

resource "google_compute_global_forwarding_rule" "psc_apis" {
  project               = google_project.this["network"].project_id
  name                  = "${replace(local.prefix, "-", "")}psc" # PSC names: letters and digits only
  target                = "vpc-sc"
  network               = google_compute_network.shared.id
  ip_address            = google_compute_global_address.psc_apis.id
  load_balancing_scheme = ""
}

# Inside the VPC, *.googleapis.com resolves to the PSC endpoint. A DNS response policy (not a private
# zone) answers these names locally, so no zone exists that could be read or spoofed from outside.
resource "google_dns_response_policy" "googleapis" {
  project              = google_project.this["network"].project_id
  response_policy_name = "${local.prefix}-googleapis"
  description          = "Google APIs through Private Service Connect"

  networks {
    network_url = google_compute_network.shared.id
  }
}

resource "google_dns_response_policy_rule" "googleapis" {
  for_each = { restricted = "restricted.googleapis.com.", wildcard = "*.googleapis.com." }

  project         = google_project.this["network"].project_id
  response_policy = google_dns_response_policy.googleapis.response_policy_name
  rule_name       = "googleapis-${each.key}"
  dns_name        = each.value

  local_data {
    local_datas {
      name    = each.value
      type    = "A"
      ttl     = 300
      rrdatas = [local.cidr.psc]
    }
  }
}

# Hospital EHR and labs (Epic, Cerner or a local system) over HA VPN. Prefer Dedicated or Partner
# Interconnect for production volumes; this VPN is created only when peer IPs are given.
resource "google_compute_ha_vpn_gateway" "ehr" {
  count   = length(var.ehr_vpn_peer_ips) > 0 ? 1 : 0
  project = google_project.this["network"].project_id
  name    = "${local.prefix}-ehr-vpn"
  region  = var.region
  network = google_compute_network.shared.id
}

resource "google_compute_external_vpn_gateway" "ehr" {
  count           = length(var.ehr_vpn_peer_ips) > 0 ? 1 : 0
  project         = google_project.this["network"].project_id
  name            = "${local.prefix}-ehr-peer"
  redundancy_type = length(var.ehr_vpn_peer_ips) > 1 ? "TWO_IPS_REDUNDANCY" : "SINGLE_IP_INTERNALLY_REDUNDANT"

  dynamic "interface" {
    for_each = var.ehr_vpn_peer_ips
    content {
      id         = interface.key
      ip_address = interface.value
    }
  }
}

resource "google_compute_router" "ehr" {
  count   = length(var.ehr_vpn_peer_ips) > 0 ? 1 : 0
  project = google_project.this["network"].project_id
  name    = "${local.prefix}-ehr-router"
  region  = var.region
  network = google_compute_network.shared.id

  bgp {
    asn               = 64514
    advertise_mode    = "CUSTOM"
    advertised_groups = []
    advertised_ip_ranges {
      range = local.cidr.app # the EHR sees only the app tier, never the PHI data tier
    }
  }
}

resource "google_compute_vpn_tunnel" "ehr" {
  count                           = length(var.ehr_vpn_peer_ips) > 0 ? 2 : 0
  project                         = google_project.this["network"].project_id
  name                            = "${local.prefix}-ehr-tunnel-${count.index}"
  region                          = var.region
  vpn_gateway                     = google_compute_ha_vpn_gateway.ehr[0].id
  vpn_gateway_interface           = count.index
  peer_external_gateway           = google_compute_external_vpn_gateway.ehr[0].id
  peer_external_gateway_interface = min(count.index, length(var.ehr_vpn_peer_ips) - 1)
  shared_secret                   = var.ehr_vpn_shared_secret
  router                          = google_compute_router.ehr[0].id
  ike_version                     = 2
}

# ==================================================================================================
# PHASE 1, STEP 3: Customer-managed encryption keys (CMEK) and VPC Service Controls
# ==================================================================================================

resource "google_kms_key_ring" "phi" {
  project  = google_project.this["security"].project_id
  name     = "${local.prefix}-phi"
  location = var.region

  depends_on = [google_project_service.apis]
}

# One key per service, so a key can be disabled for one store without touching the others.
resource "google_kms_crypto_key" "keys" {
  for_each = toset(["healthcare", "sql", "redis", "storage", "pubsub", "gke", "disks", "artifacts", "secrets", "logging", "aiplatform"])

  name            = each.value
  key_ring        = google_kms_key_ring.phi.id
  purpose         = "ENCRYPT_DECRYPT"
  rotation_period = "7776000s" # 90 days

  version_template {
    algorithm        = "GOOGLE_SYMMETRIC_ENCRYPTION"
    protection_level = var.key_protection_level
  }

  lifecycle {
    prevent_destroy = true # destroying a key destroys every byte encrypted with it
  }
}

# Each Google service encrypts with our key through its own service agent.
locals {
  numbers = { for k, p in google_project.this : k => p.number }
  service_agents = {
    healthcare = "service-${local.numbers.data}@gcp-sa-healthcare.iam.gserviceaccount.com"
    sql        = "service-${local.numbers.data}@gcp-sa-cloud-sql.iam.gserviceaccount.com"
    redis      = "service-${local.numbers.data}@cloud-redis.iam.gserviceaccount.com"
    storage    = "service-${local.numbers.data}@gs-project-accounts.iam.gserviceaccount.com"
    pubsub     = "service-${local.numbers.app}@gcp-sa-pubsub.iam.gserviceaccount.com"
    gke        = "service-${local.numbers.app}@container-engine-robot.iam.gserviceaccount.com"
    disks      = "service-${local.numbers.app}@compute-system.iam.gserviceaccount.com"
    artifacts  = "service-${local.numbers.app}@gcp-sa-artifactregistry.iam.gserviceaccount.com"
    secrets    = "service-${local.numbers.security}@gcp-sa-secretmanager.iam.gserviceaccount.com"
    aiplatform = "service-${local.numbers.app}@gcp-sa-aiplatform.iam.gserviceaccount.com"
  }
}

resource "google_kms_crypto_key_iam_member" "service_agents" {
  for_each = local.service_agents

  crypto_key_id = google_kms_crypto_key.keys[each.key].id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = "serviceAccount:${each.value}"
}

# Data-tier Pub/Sub topics live in the data project too, so its Pub/Sub agent needs the key.
resource "google_kms_crypto_key_iam_member" "pubsub_data" {
  crypto_key_id = google_kms_crypto_key.keys["pubsub"].id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = "serviceAccount:service-${local.numbers.data}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

# VPC Service Controls: the four projects form one perimeter. Copying PHI to a project outside it,
# even with valid IAM, is refused. Start with the dry-run spec, read the violation logs for a week,
# then set use_explicit_dry_run_spec = false so `status` is enforced.
resource "google_access_context_manager_service_perimeter" "phi" {
  parent = "accessPolicies/${var.access_policy_id}"
  name   = "accessPolicies/${var.access_policy_id}/servicePerimeters/${replace(local.prefix, "-", "_")}_phi"
  title  = "${local.prefix}-phi"

  perimeter_type            = "PERIMETER_TYPE_REGULAR"
  use_explicit_dry_run_spec = !local.prod

  status {
    resources           = [for p in google_project.this : "projects/${p.number}"]
    restricted_services = local.restricted_services
    vpc_accessible_services {
      enable_restriction = true
      allowed_services   = ["RESTRICTED-SERVICES"]
    }
  }

  spec {
    resources           = [for p in google_project.this : "projects/${p.number}"]
    restricted_services = local.restricted_services
    vpc_accessible_services {
      enable_restriction = true
      allowed_services   = ["RESTRICTED-SERVICES"]
    }
  }
}

# Sensitive Data Protection (Cloud DLP) inspect template: what the orchestrator de-identifies before
# any text reaches the model. Custom info types cover identifiers the built-in ones do not.
resource "google_data_loss_prevention_inspect_template" "phi" {
  parent       = "projects/${google_project.this["security"].project_id}/locations/${var.region}"
  display_name = "phi-before-model"
  description  = "PHI the orchestrator replaces with tokens before a prompt leaves the pod"

  inspect_config {
    min_likelihood = "POSSIBLE"

    dynamic "info_types" {
      for_each = ["PERSON_NAME", "PHONE_NUMBER", "EMAIL_ADDRESS", "DATE_OF_BIRTH", "STREET_ADDRESS", "PASSPORT", "IP_ADDRESS"]
      content {
        name = info_types.value
      }
    }

    custom_info_types {
      info_type {
        name = "QATAR_ID"
      }
      regex {
        pattern = "\\b[23]\\d{10}\\b"
      }
      likelihood = "LIKELY"
    }

    custom_info_types {
      info_type {
        name = "HOSPITAL_MRN"
      }
      regex {
        pattern = "\\bMRN-\\d{4,10}\\b"
      }
      likelihood = "VERY_LIKELY"
    }
  }

  depends_on = [google_project_service.apis]
}

# ==================================================================================================
# PHASE 2, STEP 1: Cloud Healthcare API FHIR R4 store
# ==================================================================================================

resource "google_healthcare_dataset" "clinical" {
  project   = google_project.this["data"].project_id
  name      = "clinical"
  location  = var.region
  time_zone = "Asia/Qatar"

  encryption_spec {
    kms_key_name = google_kms_crypto_key.keys["healthcare"].id
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}

resource "google_pubsub_topic" "fhir_changes" {
  project      = google_project.this["data"].project_id
  name         = "fhir-changes"
  kms_key_name = google_kms_crypto_key.keys["pubsub"].id

  message_storage_policy {
    allowed_persistence_regions = [var.region]
  }

  depends_on = [google_kms_crypto_key_iam_member.pubsub_data, google_project_service.apis]
}

resource "google_healthcare_fhir_store" "r4" {
  name    = "fhir-r4"
  dataset = google_healthcare_dataset.clinical.id
  version = "R4"

  enable_update_create          = false # clients cannot pick resource ids
  disable_referential_integrity = false
  disable_resource_versioning   = false # keep history: who changed what, and the previous value
  enable_history_import         = false

  # Every create, update and delete is published, so Phase 6 can replay changes into the DR store.
  notification_configs {
    pubsub_topic       = google_pubsub_topic.fhir_changes.id
    send_full_resource = false
  }

  labels = { data_class = "phi" }
}

resource "google_pubsub_topic_iam_member" "healthcare_publisher" {
  project = google_project.this["data"].project_id
  topic   = google_pubsub_topic.fhir_changes.name
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${local.service_agents.healthcare}"
}

# ==================================================================================================
# PHASE 2, STEP 2: Cloud SQL for PostgreSQL (agent long-term memory and transactional state)
# ==================================================================================================

resource "google_sql_database_instance" "primary" {
  project             = google_project.this["data"].project_id
  name                = "${local.prefix}-agent-state"
  region              = var.region
  database_version    = "POSTGRES_17"
  encryption_key_name = google_kms_crypto_key.keys["sql"].id
  deletion_protection = local.prod

  settings {
    tier              = var.sql_tier
    edition           = "ENTERPRISE_PLUS"
    availability_type = "REGIONAL" # synchronous standby in another zone, automatic failover
    disk_type         = "PD_SSD"
    disk_autoresize   = true

    location_preference {
      zone           = local.zones[0]
      secondary_zone = local.zones[1]
    }

    ip_configuration {
      ipv4_enabled                                  = false # no public IP, ever
      private_network                               = google_compute_network.shared.id
      enable_private_path_for_google_cloud_services = true
      ssl_mode                                      = "TRUSTED_CLIENT_CERTIFICATE_REQUIRED"
    }

    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = true
      transaction_log_retention_days = 7
      location                       = var.region
      start_time                     = "23:00" # 02:00 in Doha

      backup_retention_settings {
        retained_backups = 30
        retention_unit   = "COUNT"
      }
    }

    database_flags {
      name  = "cloudsql.iam_authentication"
      value = "on" # pods sign in with their Google identity, no database password
    }
    database_flags {
      name  = "cloudsql.enable_pgaudit"
      value = "on"
    }
    database_flags {
      name  = "pgaudit.log"
      value = "ddl,role,write"
    }
    database_flags {
      name  = "log_connections"
      value = "on"
    }
    database_flags {
      name  = "log_disconnections"
      value = "on"
    }
    database_flags {
      name  = "log_min_error_statement"
      value = "error"
    }
    database_flags {
      name  = "log_checkpoints"
      value = "on"
    }
    database_flags {
      name  = "log_lock_waits"
      value = "on"
    }
    database_flags {
      name  = "log_temp_files"
      value = "0"
    }

    insights_config {
      query_insights_enabled  = true
      record_application_tags = true
      record_client_address   = false
    }

    maintenance_window {
      day          = 5 # Friday
      hour         = 0 # 03:00 in Doha
      update_track = "stable"
    }

    password_validation_policy {
      enable_password_policy      = true
      min_length                  = 16
      complexity                  = "COMPLEXITY_DEFAULT"
      disallow_username_substring = true
    }
  }

  depends_on = [google_service_networking_connection.psa, google_kms_crypto_key_iam_member.service_agents]
}

# Read replicas in the other two zones (the diagram's me-central1-b and -c) for read-heavy recall.
resource "google_sql_database_instance" "read_replica" {
  for_each = toset(slice(local.zones, 1, 3))

  project              = google_project.this["data"].project_id
  name                 = "${local.prefix}-agent-state-ro-${substr(each.value, -1, 1)}"
  region               = var.region
  database_version     = "POSTGRES_17"
  master_instance_name = google_sql_database_instance.primary.name
  encryption_key_name  = google_kms_crypto_key.keys["sql"].id
  deletion_protection  = local.prod

  replica_configuration {
    failover_target = false
  }

  settings {
    tier              = var.sql_tier
    edition           = "ENTERPRISE_PLUS"
    availability_type = "ZONAL"
    disk_autoresize   = true

    location_preference {
      zone = each.value
    }

    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.shared.id
      ssl_mode        = "TRUSTED_CLIENT_CERTIFICATE_REQUIRED"
    }

    database_flags {
      name  = "cloudsql.iam_authentication"
      value = "on"
    }
    database_flags {
      name  = "log_connections"
      value = "on"
    }
    database_flags {
      name  = "log_disconnections"
      value = "on"
    }
    database_flags {
      name  = "log_checkpoints"
      value = "on"
    }
    database_flags {
      name  = "log_lock_waits"
      value = "on"
    }
  }
}

resource "google_sql_database" "agent" {
  project  = google_project.this["data"].project_id
  name     = "agent_state"
  instance = google_sql_database_instance.primary.name
}

# ==================================================================================================
# PHASE 2, STEP 3: Memorystore for Redis (ephemeral session state and the de-identification token map)
# ==================================================================================================

resource "google_redis_instance" "session" {
  project            = google_project.this["data"].project_id
  name               = "${local.prefix}-session"
  region             = var.region
  tier               = "STANDARD_HA" # primary and replica in different zones
  memory_size_gb     = local.prod ? 16 : 5
  redis_version      = "REDIS_7_2"
  replica_count      = local.prod ? 2 : 1
  read_replicas_mode = "READ_REPLICAS_ENABLED"

  location_id             = local.zones[0]
  alternative_location_id = local.zones[1]

  authorized_network      = google_compute_network.shared.id
  connect_mode            = "PRIVATE_SERVICE_ACCESS"
  reserved_ip_range       = google_compute_global_address.psa.name
  auth_enabled            = true
  transit_encryption_mode = "SERVER_AUTHENTICATION" # TLS on 6378
  customer_managed_key    = google_kms_crypto_key.keys["redis"].id

  # Token map entries expire on their own (TTL set by the orchestrator); evict the oldest under pressure.
  redis_configs = {
    "maxmemory-policy" = "volatile-ttl"
  }

  persistence_config {
    persistence_mode = "DISABLED" # ephemeral by design: nothing here outlives a session
  }

  maintenance_policy {
    weekly_maintenance_window {
      day = "FRIDAY"
      start_time {
        hours   = 0
        minutes = 0
      }
    }
  }

  depends_on = [google_service_networking_connection.psa, google_kms_crypto_key_iam_member.service_agents]
}

# The Redis AUTH string goes to Secret Manager (regional, CMEK) for the orchestrator to read at start.
resource "google_secret_manager_regional_secret" "redis_auth" {
  project   = google_project.this["security"].project_id
  secret_id = "redis-auth"
  location  = var.region

  customer_managed_encryption {
    kms_key_name = google_kms_crypto_key.keys["secrets"].id
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}

resource "google_secret_manager_regional_secret_version" "redis_auth" {
  secret      = google_secret_manager_regional_secret.redis_auth.id
  secret_data = google_redis_instance.session.auth_string # also in state: keep state CMEK-encrypted
}

# ==================================================================================================
# PHASE 2, STEP 4: Cloud Storage (DICOM imaging and clinical documents)
# ==================================================================================================

# The access-log bucket is the end of the logging chain: it does not log its own reads (that would loop).
# Its contents are protected by the perimeter, CMEK and Data Access audit logs instead.
resource "google_storage_bucket" "access_logs" { # NOSONAR: end of the logging chain
  project                     = google_project.this["data"].project_id
  name                        = "${local.prefix}-access-logs"
  location                    = upper(var.region)
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false

  versioning {
    enabled = true
  }

  encryption {
    default_kms_key_name = google_kms_crypto_key.keys["storage"].id
  }

  lifecycle_rule {
    condition {
      age = 400
    }
    action {
      type = "Delete"
    }
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}

resource "google_storage_bucket" "phi" {
  for_each = {
    dicom = "DICOM imaging studies (also served as DICOMweb from a Healthcare API DICOM store if needed)"
    docs  = "Clinical documents: discharge letters, referrals, scanned forms"
  }

  project                     = google_project.this["data"].project_id
  name                        = "${local.prefix}-${each.key}"
  location                    = upper(var.region)
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  labels                      = { data_class = "phi", content = each.key }

  versioning {
    enabled = true
  }

  encryption {
    default_kms_key_name = google_kms_crypto_key.keys["storage"].id
  }

  logging {
    log_bucket        = google_storage_bucket.access_logs.name
    log_object_prefix = each.key
  }

  soft_delete_policy {
    retention_duration_seconds = 2592000 # 30 days to recover a deleted object
  }

  lifecycle_rule {
    condition {
      age = 90
    }
    action {
      type          = "SetStorageClass"
      storage_class = "NEARLINE"
    }
  }

  lifecycle_rule {
    condition {
      age = 365
    }
    action {
      type          = "SetStorageClass"
      storage_class = "ARCHIVE"
    }
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}

# ==================================================================================================
# PHASE 3, STEP 1: Regional GKE cluster, its node identity and the workload identities
# ==================================================================================================

resource "google_service_account" "gke_nodes" {
  project      = google_project.this["app"].project_id
  account_id   = "gke-nodes"
  display_name = "GKE nodes (logs, metrics and image pulls only)"
}

resource "google_project_iam_member" "gke_nodes" {
  for_each = toset(["roles/logging.logWriter", "roles/monitoring.metricWriter", "roles/monitoring.viewer",
  "roles/stackdriver.resourceMetadata.writer", "roles/artifactregistry.reader", "roles/autoscaling.metricsWriter"])

  project = google_project.this["app"].project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.gke_nodes.email}"
}

# Shared VPC: the app project's GKE service agent may use the host network and the app subnet only.
resource "google_project_iam_member" "gke_host_agent" {
  project = google_project.this["network"].project_id
  role    = "roles/container.hostServiceAgentUser"
  member  = "serviceAccount:${local.service_agents.gke}"
}

resource "google_compute_subnetwork_iam_member" "app_network_users" {
  for_each = toset([
    "serviceAccount:${local.service_agents.gke}",
    "serviceAccount:${local.numbers.app}@cloudservices.gserviceaccount.com",
  ])

  project    = google_project.this["network"].project_id
  region     = var.region
  subnetwork = google_compute_subnetwork.app.name
  role       = "roles/compute.networkUser"
  member     = each.value
}

resource "google_artifact_registry_repository" "agents" {
  project       = google_project.this["app"].project_id
  location      = var.region
  repository_id = "agents"
  format        = "DOCKER"
  kms_key_name  = google_kms_crypto_key.keys["artifacts"].id

  docker_config {
    immutable_tags = true # a tag always means the same image, which Binary Authorization relies on
  }

  vulnerability_scanning_config {
    enablement_config = "INHERITED"
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}

resource "google_container_cluster" "agents" {
  project  = google_project.this["app"].project_id
  name     = "${local.prefix}-agents"
  location = var.region # regional: control plane and nodes across me-central1-a, -b and -c

  network         = google_compute_network.shared.id
  subnetwork      = google_compute_subnetwork.app.id
  networking_mode = "VPC_NATIVE"
  ip_allocation_policy {
    cluster_secondary_range_name  = "pods"
    services_secondary_range_name = "services"
  }

  # Node pools are managed below, so the cluster starts with none (needs GKE 1.36.4 or later, which the
  # REGULAR channel gives). node_config is only the baseline for any node GKE creates outside our pool.
  initial_node_count = 0
  node_config {
    service_account = google_service_account.gke_nodes.email
    oauth_scopes    = ["https://www.googleapis.com/auth/cloud-platform"]
    workload_metadata_config {
      mode = "GKE_METADATA"
    }
    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }

  master_auth {
    client_certificate_config {
      issue_client_certificate = false
    }
  }

  release_channel {
    channel = "REGULAR"
  }

  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = true
    master_ipv4_cidr_block  = local.cidr.gke
  }

  master_authorized_networks_config {
    dynamic "cidr_blocks" {
      for_each = var.admin_cidrs
      content {
        cidr_block   = cidr_blocks.value
        display_name = "admin-${cidr_blocks.key}"
      }
    }
  }

  workload_identity_config {
    workload_pool = "${google_project.this["app"].project_id}.svc.id.goog"
  }

  datapath_provider     = "ADVANCED_DATAPATH" # Dataplane V2 enforces the NetworkPolicies in phase 3
  enable_shielded_nodes = true

  database_encryption {
    state    = "ENCRYPTED"
    key_name = google_kms_crypto_key.keys["gke"].id
  }

  binary_authorization {
    evaluation_mode = "PROJECT_SINGLETON_POLICY_ENFORCE"
  }

  security_posture_config {
    mode               = "BASIC"
    vulnerability_mode = "VULNERABILITY_ENTERPRISE"
  }

  gateway_api_config {
    channel = "CHANNEL_STANDARD"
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

  deletion_protection = local.prod

  depends_on = [google_project_iam_member.gke_host_agent, google_compute_subnetwork_iam_member.app_network_users,
  google_kms_crypto_key_iam_member.service_agents]
}

resource "google_container_node_pool" "agents" {
  project  = google_project.this["app"].project_id
  name     = "agents"
  cluster  = google_container_cluster.agents.id
  location = var.region

  autoscaling {
    total_min_node_count = local.prod ? 3 : 1
    total_max_node_count = local.prod ? 60 : 6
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
    machine_type      = "n2-standard-8"
    service_account   = google_service_account.gke_nodes.email
    oauth_scopes      = ["https://www.googleapis.com/auth/cloud-platform"]
    boot_disk_kms_key = google_kms_crypto_key.keys["disks"].id
    tags              = ["gke-app", "egress-nat"]

    workload_metadata_config {
      mode = "GKE_METADATA"
    }
    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }
}

# Workload identities: one Google service account per Kubernetes service account in k8s-agents.yaml.
locals {
  workloads = {
    orchestrator = { namespace = "agents", ksa = "agent-orchestrator" }
    mcp-fhir     = { namespace = "mcp-tools", ksa = "mcp-fhir" }
  }
}

resource "google_service_account" "workload" {
  for_each = local.workloads

  project      = google_project.this["app"].project_id
  account_id   = each.key
  display_name = "GKE workload ${each.value.namespace}/${each.value.ksa}"
}

resource "google_service_account_iam_member" "workload_identity" {
  for_each = local.workloads

  service_account_id = google_service_account.workload[each.key].name
  role               = "roles/iam.workloadIdentityUser"
  member             = "serviceAccount:${google_project.this["app"].project_id}.svc.id.goog[${each.value.namespace}/${each.value.ksa}]"
}

# The orchestrator: calls models, reads its own secret, signs in to Cloud SQL as itself, uses DLP.
# It has no FHIR rights: only the MCP server reads patient records.
resource "google_project_iam_member" "orchestrator_app" {
  for_each = toset(["roles/aiplatform.user", "roles/pubsub.subscriber"])

  project = google_project.this["app"].project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.workload["orchestrator"].email}"
}

resource "google_project_iam_member" "orchestrator_data" {
  for_each = toset(["roles/cloudsql.client", "roles/cloudsql.instanceUser"])

  project = google_project.this["data"].project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.workload["orchestrator"].email}"
}

resource "google_project_iam_member" "orchestrator_dlp" {
  project = google_project.this["security"].project_id
  role    = "roles/dlp.user"
  member  = "serviceAccount:${google_service_account.workload["orchestrator"].email}"
}

resource "google_secret_manager_regional_secret_iam_member" "orchestrator_redis" {
  project   = google_project.this["security"].project_id
  location  = var.region
  secret_id = google_secret_manager_regional_secret.redis_auth.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.workload["orchestrator"].email}"
}

resource "google_sql_user" "orchestrator" {
  project  = google_project.this["data"].project_id
  instance = google_sql_database_instance.primary.name
  name     = trimsuffix(google_service_account.workload["orchestrator"].email, ".gserviceaccount.com")
  type     = "CLOUD_IAM_SERVICE_ACCOUNT"
}

# The MCP FHIR server: reads patients and slots, creates appointments, on this one FHIR store only.
resource "google_healthcare_fhir_store_iam_member" "mcp_fhir" {
  fhir_store_id = google_healthcare_fhir_store.r4.id
  role          = "roles/healthcare.fhirResourceEditor"
  member        = "serviceAccount:${google_service_account.workload["mcp-fhir"].email}"
}

resource "google_storage_bucket_iam_member" "mcp_docs_reader" {
  bucket = google_storage_bucket.phi["docs"].name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.workload["mcp-fhir"].email}"
}

# Agent tasks queue that KEDA scales the orchestrator on (Phase 4, step 2).
resource "google_pubsub_topic" "agent_tasks" {
  project      = google_project.this["app"].project_id
  name         = "agent-tasks"
  kms_key_name = google_kms_crypto_key.keys["pubsub"].id

  message_storage_policy {
    allowed_persistence_regions = [var.region]
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents, google_project_service.apis]
}

resource "google_pubsub_subscription" "agent_tasks" {
  project                    = google_project.this["app"].project_id
  name                       = "agent-tasks-orchestrator"
  topic                      = google_pubsub_topic.agent_tasks.id
  ack_deadline_seconds       = 120
  message_retention_duration = "86400s"

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "300s"
  }
}

# Cross-region warm standby replica (Phase 6). Created only when var.dr_region is set.
resource "google_sql_database_instance" "dr_replica" {
  count = var.dr_region == "" ? 0 : 1

  project              = google_project.this["data"].project_id
  name                 = "${local.prefix}-agent-state-dr"
  region               = var.dr_region
  database_version     = "POSTGRES_17"
  master_instance_name = google_sql_database_instance.primary.name
  deletion_protection  = local.prod
  encryption_key_name  = var.dr_kms_key # a key ring in the DR region; CMEK keys are regional

  replica_configuration {
    failover_target = false
  }

  settings {
    tier              = var.sql_tier
    edition           = "ENTERPRISE_PLUS"
    availability_type = "ZONAL"

    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.shared.id
      ssl_mode        = "TRUSTED_CLIENT_CERTIFICATE_REQUIRED"
    }

    database_flags {
      name  = "cloudsql.iam_authentication"
      value = "on"
    }
    database_flags {
      name  = "log_connections"
      value = "on"
    }
    database_flags {
      name  = "log_disconnections"
      value = "on"
    }
    database_flags {
      name  = "log_checkpoints"
      value = "on"
    }
    database_flags {
      name  = "log_lock_waits"
      value = "on"
    }
  }
}

# Vector Search for the clinical RAG tool: approved patient-education leaflets and clinical
# guidelines, embedded with a Gemini embedding model and served from a private endpoint in Doha.
# Only text the clinical governance team approved goes in; no patient data is ever embedded here.
resource "google_storage_bucket" "kb_embeddings" {
  project                     = google_project.this["app"].project_id
  name                        = "${local.prefix}-kb-embeddings"
  location                    = upper(var.region)
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  logging {
    log_bucket        = google_storage_bucket.access_logs.name
    log_object_prefix = "kb-embeddings"
  }

  versioning {
    enabled = true
  }

  encryption {
    default_kms_key_name = google_kms_crypto_key.keys["storage"].id
  }

  depends_on = [google_kms_crypto_key_iam_member.storage_app]
}

resource "google_kms_crypto_key_iam_member" "storage_app" {
  crypto_key_id = google_kms_crypto_key.keys["storage"].id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = "serviceAccount:service-${local.numbers.app}@gs-project-accounts.iam.gserviceaccount.com"
}

resource "google_vertex_ai_index" "clinical_kb" {
  project      = google_project.this["app"].project_id
  region       = var.region
  display_name = "clinical-knowledge-base"
  description  = "Approved leaflets and guidelines for the clinical RAG tool"

  metadata {
    contents_delta_uri = "gs://${google_storage_bucket.kb_embeddings.name}/embeddings/"
    config {
      dimensions                  = 768
      approximate_neighbors_count = 50
      distance_measure_type       = "DOT_PRODUCT_DISTANCE"
      shard_size                  = "SHARD_SIZE_SMALL"
      algorithm_config {
        tree_ah_config {
          leaf_node_embedding_count    = 1000
          leaf_nodes_to_search_percent = 10
        }
      }
    }
  }

  index_update_method = "BATCH_UPDATE"

  encryption_spec {
    kms_key_name = google_kms_crypto_key.keys["aiplatform"].id
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}

# Private Service Connect endpoint: queries never cross the internet, and only the app project may connect.
resource "google_vertex_ai_index_endpoint" "clinical_kb" {
  project      = google_project.this["app"].project_id
  region       = var.region
  display_name = "clinical-kb-private"

  private_service_connect_config {
    enable_private_service_connect = true
    project_allowlist              = [google_project.this["app"].project_id]
  }

  encryption_spec {
    kms_key_name = google_kms_crypto_key.keys["aiplatform"].id
  }

  depends_on = [google_kms_crypto_key_iam_member.service_agents]
}
