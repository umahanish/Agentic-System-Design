variable "project_id" {
  type = string
}

variable "region" {
  description = "Choose it from data residency first, then latency (blueprint step 02)."
  type        = string
}

variable "environment" {
  type    = string
  default = "dev"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging or prod."
  }
}

variable "name" {
  type    = string
  default = "brightly-llm"
}

variable "owner" {
  type = string
}

variable "subnet_cidr" {
  type    = string
  default = "10.60.0.0/20"
}

variable "pods_cidr" {
  type    = string
  default = "10.64.0.0/14"
}

variable "services_cidr" {
  type    = string
  default = "10.68.0.0/20"
}

variable "api_authorized_cidrs" {
  description = "CIDRs that may reach the control plane. Empty = private endpoint only."
  type        = list(string)
  default     = []
}

variable "cpu_machine_type" {
  type    = string
  default = "n2-standard-8"
}

variable "gpu_machine_type" {
  type    = string
  default = "g2-standard-8"
}

variable "gpu_accelerator_type" {
  type    = string
  default = "nvidia-l4"
}

variable "gpu_zones" {
  description = "Zones that offer the GPU type. Empty = all of the cluster's zones."
  type        = list(string)
  default     = []
}

variable "gpu_max_nodes_per_zone" {
  type    = number
  default = 2
}

variable "billing_account" {
  description = "Billing account id for the budget. Empty = no budget resource (create one in the console)."
  type        = string
  default     = ""
}

variable "monthly_budget_usd" {
  type    = number
  default = 300
}

variable "agent_namespace" {
  type    = string
  default = "agent-banking"
}

variable "model_namespace" {
  type    = string
  default = "model-serving"
}
