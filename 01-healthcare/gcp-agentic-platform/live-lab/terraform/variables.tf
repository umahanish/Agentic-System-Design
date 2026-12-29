variable "project_id" {
  description = "Your own sandbox project. Never a project that holds real patient data."
  type        = string
}

variable "region" {
  description = "me-central1 is Doha."
  type        = string
  default     = "me-central1"
}

variable "run_id" {
  description = "Change it (2, 3, ...) for each new run: a KMS key ring name can never be reused, even after teardown."
  type        = string
  default     = "1"

  validation {
    condition     = can(regex("^[a-z0-9]{1,8}$", var.run_id))
    error_message = "Use up to 8 lowercase letters or digits."
  }
}
