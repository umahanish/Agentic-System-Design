variable "project_id" {
  description = "The -apps project that holds the external Application Load Balancer in front of Apigee."
  type        = string
}

variable "allowed_regions" {
  description = "ISO 3166 country codes allowed to reach the patient and clinician APIs. Empty allows all."
  type        = list(string)
  default     = ["QA"]
}

variable "chat_requests_per_minute" {
  description = "Chat requests a minute one client IP may send before it is throttled."
  type        = number
  default     = 30
}

variable "max_body_bytes" {
  description = "Largest chat request body accepted. Long prompts are the cheapest way to drain tokens."
  type        = number
  default     = 16384
}

variable "attestor_crypto_key" {
  description = "The attestor's asymmetric signing key: projects/P/locations/me-central1/keyRings/binauthz/cryptoKeys/attestor."
  type        = string
}

variable "attestor_key_version" {
  description = "The key version whose public key the attestor trusts."
  type        = number
  default     = 1
}

variable "trusted_third_party_images" {
  description = "Image patterns admitted without our attestation (KEDA, the OTel collector). Better: mirror them into Artifact Registry and sign them too."
  type        = list(string)
  default = [
    "ghcr.io/kedacore/*",
    "otel/opentelemetry-collector-contrib*",
  ]
}

variable "create_apigee" {
  description = "Create the Apigee organization and instance. Off by default: Apigee is billed, and a project has one organization."
  type        = bool
  default     = false
}

variable "apigee_runtime_key" {
  description = "CMEK key in me-central1 for the Apigee runtime database and instance disks."
  type        = string
  default     = null
}

variable "apigee_consumer_data_key" {
  description = "CMEK key in me-central1 for API consumer data (data residency)."
  type        = string
  default     = null
}

variable "apigee_control_plane_key" {
  description = "CMEK key for control plane data in the Qatar jurisdiction. Check the key location Apigee asks for when you provision."
  type        = string
  default     = null
}
