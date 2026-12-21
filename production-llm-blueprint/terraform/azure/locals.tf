data "azurerm_client_config" "current" {}

locals {
  prefix = "${var.name}-${var.environment}"
  # Some Azure names allow only lowercase letters and digits.
  compact = substr(replace(lower("${var.name}${var.environment}"), "/[^a-z0-9]/", ""), 0, 18)
  prod    = var.environment == "prod"
  zones   = ["1", "2", "3"]

  tags = {
    project     = var.name
    environment = var.environment
    owner       = var.owner
    managed_by  = "terraform"
    blueprint   = "production-llm-blueprint"
  }
}

# The bootstrap root (step 03) makes this resource group, so the pipeline's roles can stop at it.
data "azurerm_resource_group" "main" {
  name = "${local.prefix}-rg"
}
