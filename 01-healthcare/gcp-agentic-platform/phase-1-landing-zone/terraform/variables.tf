variable "org_id" {
  description = "Numeric Google Cloud organization id. The folder and projects are created under it."
  type        = string
}

variable "billing_account" {
  description = "Billing account id (XXXXXX-XXXXXX-XXXXXX) for the four projects."
  type        = string
}

variable "access_policy_id" {
  description = "Access Context Manager policy number for the organization (VPC Service Controls)."
  type        = string
}

variable "prefix" {
  description = "Short lowercase prefix for project ids and resource names, for example hc-doha."
  type        = string
  default     = "hc-doha"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,11}$", var.prefix))
    error_message = "Use 3 to 12 lowercase letters, digits or dashes, starting with a letter."
  }
}

variable "environment" {
  description = "prod or nonprod. Prod turns on deletion protection and HA everywhere."
  type        = string
  default     = "nonprod"

  validation {
    condition     = contains(["prod", "nonprod"], var.environment)
    error_message = "environment must be prod or nonprod."
  }
}

variable "region" {
  description = "Primary region. me-central1 is Doha, Qatar (three zones)."
  type        = string
  default     = "me-central1"
}

variable "dr_region" {
  description = <<-EOT
    Region for the warm-standby read replica (Phase 6). Empty means no cross-region copy. Qatar has one
    Google Cloud region, so any value here sends health data out of the country: set it only after
    legal and the Ministry of Public Health rules for your organization allow it.
  EOT
  type        = string
  default     = ""
}

variable "key_protection_level" {
  description = "SOFTWARE or HSM for the CMEK keys. Use HSM where Cloud HSM is offered in the region."
  type        = string
  default     = "SOFTWARE"

  validation {
    condition     = contains(["SOFTWARE", "HSM"], var.key_protection_level)
    error_message = "key_protection_level must be SOFTWARE or HSM."
  }
}

variable "admin_cidrs" {
  description = "Private CIDRs (corporate network over Interconnect or VPN) allowed to reach the GKE control plane."
  type        = list(string)
  default     = []
}

variable "sql_tier" {
  description = "Cloud SQL machine tier for the primary and its read replicas."
  type        = string
  default     = "db-perf-optimized-N-4"
}

variable "ehr_vpn_peer_ips" {
  description = "Public IPs of the hospital EHR's two VPN gateways. Empty list means no HA VPN (use Interconnect instead)."
  type        = list(string)
  default     = []
}

variable "ehr_vpn_shared_secret" {
  description = "IKE shared secret for the EHR VPN tunnels. Pass it from Secret Manager in the pipeline, never in a file."
  type        = string
  default     = null
  sensitive   = true
}

variable "ehr_cidrs" {
  description = "Hospital EHR and lab networks reached over Interconnect or VPN."
  type        = list(string)
  default     = ["10.200.0.0/16"]
}

variable "dr_kms_key" {
  description = "CMEK key in var.dr_region for the DR replica (projects/.../locations/DR_REGION/keyRings/.../cryptoKeys/sql)."
  type        = string
  default     = null
}
