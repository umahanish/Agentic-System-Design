variable "subscription_id" {
  description = "Azure subscription to deploy into."
  type        = string
}

variable "location" {
  description = "Azure region. Choose it from data residency first, then latency (blueprint step 02)."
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

variable "kubernetes_version" {
  description = "AKS minor version. Check the AKS release calendar before you change it."
  type        = string
  default     = "1.37"
}

variable "vnet_cidr" {
  type    = string
  default = "10.50.0.0/16"
}

variable "api_authorized_cidrs" {
  description = "CIDRs allowed to reach the public API server. Empty = private cluster."
  type        = list(string)
  default     = []
}

variable "admin_group_object_ids" {
  description = "Entra ID groups that get cluster admin."
  type        = list(string)
  default     = []
}

variable "system_vm_size" {
  type    = string
  default = "Standard_D4ds_v5"
}

variable "cpu_vm_size" {
  description = "Nodes for the agent pods and the platform add-ons."
  type        = string
  default     = "Standard_D8ds_v5"
}

variable "gpu_vm_size" {
  description = "Nodes for the self-hosted model (vLLM)."
  type        = string
  default     = "Standard_NC4as_T4_v3"
}

variable "gpu_max_nodes" {
  type    = number
  default = 3
}

variable "monthly_budget_usd" {
  type    = number
  default = 300
}

variable "budget_email" {
  type = string
}

variable "agent_namespace" {
  type    = string
  default = "agent-banking"
}

variable "model_namespace" {
  type    = string
  default = "model-serving"
}

variable "foundry_account_id" {
  description = "Resource id of the Microsoft Foundry resource where you deployed Claude (step 09). Empty = skip."
  type        = string
  default     = ""
}

variable "budget_start_date" {
  description = "First day of the month the budget starts, for example 2027-01-01T00:00:00Z."
  type        = string
  default     = "2027-01-01T00:00:00Z"
}
