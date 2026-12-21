terraform {
  required_version = ">= 1.10"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.0"
    }
  }

  # Partial backend: values come from `terraform init -backend-config=backend.hcl` (see the example).
  backend "azurerm" {}
}
