variable "region" {
  description = "AWS region. Choose it from data residency first, then latency (blueprint step 02)."
  type        = string
}

variable "environment" {
  description = "dev, staging or prod. Changes sizes and safety switches."
  type        = string
  default     = "dev"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging or prod."
  }
}

variable "name" {
  description = "Short name used as a prefix for every resource."
  type        = string
  default     = "brightly-llm"
}

variable "owner" {
  description = "Who to ask about these resources (a tag)."
  type        = string
}

variable "kubernetes_version" {
  description = "EKS minor version. Check the EKS version calendar before you change it."
  type        = string
  default     = "1.37"
}

variable "vpc_cidr" {
  description = "Address range for the VPC."
  type        = string
  default     = "10.40.0.0/16"
}

variable "api_public_cidrs" {
  description = "CIDRs allowed to reach the public Kubernetes API endpoint. Empty = private endpoint only."
  type        = list(string)
  default     = []
}

variable "cluster_admin_arns" {
  description = "IAM principal ARNs that get cluster-admin through EKS access entries."
  type        = list(string)
  default     = []
}

variable "single_nat_gateway" {
  description = "true: one NAT gateway (cheaper, one zone can cut egress). false: one per zone."
  type        = bool
  default     = true
}

variable "monthly_budget_usd" {
  description = "Monthly budget. Alerts go out at 50%, 80% and 100% of actual spend, and at 100% forecast."
  type        = number
  default     = 300
}

variable "budget_email" {
  description = "Where budget alerts go."
  type        = string
}

variable "bedrock_model_ids" {
  description = "Claude model ids on the bedrock-mantle endpoint that the agent may call."
  type        = list(string)
  default     = ["anthropic.claude-sonnet-5-5", "anthropic.claude-haiku-5-5"]
}

variable "agent_namespace" {
  description = "Kubernetes namespace of the banking agent (must match deploy/k8s/overlays/banking)."
  type        = string
  default     = "agent-banking"
}

variable "model_namespace" {
  description = "Kubernetes namespace of the self-hosted model tier (problem-to-production/deploy/k8s)."
  type        = string
  default     = "model-serving"
}
