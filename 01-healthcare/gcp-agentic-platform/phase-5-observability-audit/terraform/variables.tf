variable "folder_id" {
  description = "The healthcare folder from Phase 1 (folders/NNN). Its audit logs flow into the vault."
  type        = string
}

variable "app_project_id" {
  description = "The -apps project: agent metrics and alert policies."
  type        = string
}

variable "data_project_id" {
  description = "The -phi project: Cloud SQL replication lag alert."
  type        = string
}

variable "security_project_id" {
  description = "The -sec project that holds the audit vault log bucket."
  type        = string
}

variable "region" {
  description = "Log bucket location. me-central1 keeps audit records in Doha."
  type        = string
  default     = "me-central1"
}

variable "logging_kms_key" {
  description = "The Phase 1 CMEK key for logging (projects/...-sec/locations/me-central1/keyRings/...-phi/cryptoKeys/logging)."
  type        = string
}

variable "retention_days" {
  description = "Days the audit vault keeps every entry. Agree the number with legal; 6 years is a common healthcare floor."
  type        = number
  default     = 2190
}

variable "lock_vault" {
  description = "Lock the retention policy. Irreversible: nobody, including you, can shorten it or delete the bucket until entries age out."
  type        = bool
  default     = false
}

variable "auditor_group" {
  description = "Google group of compliance auditors who may read the vault, for example group:phi-auditors@example.org. Empty for none."
  type        = string
  default     = ""
}

variable "notification_channels" {
  description = "Cloud Monitoring notification channel ids for the on-call rota (PagerDuty, email, SMS)."
  type        = list(string)
  default     = []
}

variable "availability_slo" {
  description = "Share of chat requests that must finish without a tool or server error (0.995 = 99.5%)."
  type        = number
  default     = 0.995
}
