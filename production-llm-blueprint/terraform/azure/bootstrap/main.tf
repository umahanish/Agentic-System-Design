# Step 03: run once, from your own terminal (az login first). It makes:
#   1. a storage account and container for Terraform state (Entra ID only, versioned)
#   2. two user-assigned identities that trust GitHub's OIDC tokens: "plan" for pull requests and
#      "apply" for the protected environment. GitHub never holds a client secret.
terraform {
  required_version = ">= 1.10"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "azurerm" {
  features {}
  subscription_id     = var.subscription_id
  storage_use_azuread = true
}

variable "subscription_id" {
  type = string
}

variable "location" {
  type = string
}

variable "name" {
  type    = string
  default = "brightly-llm"
}

variable "github_repository" {
  description = "owner/repo that may deploy"
  type        = string
}

variable "apply_environment" {
  type    = string
  default = "production"
}

data "azurerm_subscription" "current" {}

resource "azurerm_resource_group" "state" {
  name     = "${var.name}-tfstate"
  location = var.location
}

resource "random_id" "suffix" {
  byte_length = 3
}

resource "azurerm_storage_account" "state" {
  name                            = substr("${replace(var.name, "-", "")}tf${random_id.suffix.hex}", 0, 24)
  resource_group_name             = azurerm_resource_group.state.name
  location                        = azurerm_resource_group.state.location
  account_tier                    = "Standard"
  account_replication_type        = "ZRS"
  min_tls_version                 = "TLS1_2"
  shared_access_key_enabled       = false
  allow_nested_items_to_be_public = false

  blob_properties {
    versioning_enabled = true
    delete_retention_policy {
      days = 30
    }
  }

  lifecycle {
    prevent_destroy = true # losing state means Terraform forgets what it built
  }

  identity {
    type = "SystemAssigned" # lets the service reach a customer-managed key later
  }
}

resource "azurerm_storage_container" "state" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.state.id
  container_access_type = "private"
}

locals {
  identities = {
    plan  = "repo:${var.github_repository}:pull_request"
    apply = "repo:${var.github_repository}:environment:${var.apply_environment}"
  }
}

resource "azurerm_user_assigned_identity" "github" {
  for_each            = local.identities
  name                = "${var.name}-github-${each.key}"
  resource_group_name = azurerm_resource_group.state.name
  location            = azurerm_resource_group.state.location
}

resource "azurerm_federated_identity_credential" "github" {
  for_each                  = local.identities
  name                      = "github-${each.key}"
  user_assigned_identity_id = azurerm_user_assigned_identity.github[each.key].id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = "https://token.actions.githubusercontent.com"
  subject                   = each.value
}

# Both read and write state; plan can only read the subscription, apply can change it.
resource "azurerm_role_assignment" "state" {
  for_each             = local.identities
  scope                = azurerm_storage_container.state.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.github[each.key].principal_id
}

resource "azurerm_role_assignment" "plan_reader" {
  scope                = data.azurerm_subscription.current.id
  role_definition_name = "Reader"
  principal_id         = azurerm_user_assigned_identity.github["plan"].principal_id
}

resource "azurerm_role_assignment" "apply_contributor" {
  scope                = data.azurerm_subscription.current.id
  role_definition_name = "Contributor"
  principal_id         = azurerm_user_assigned_identity.github["apply"].principal_id
}

# The main root assigns roles to workload identities, so apply also needs to manage role assignments.
# In a real company, limit this with a condition on which roles it may assign.
resource "azurerm_role_assignment" "apply_rbac_admin" {
  scope                = data.azurerm_subscription.current.id
  role_definition_name = "Role Based Access Control Administrator"
  principal_id         = azurerm_user_assigned_identity.github["apply"].principal_id
}

output "state_storage_account" {
  value = azurerm_storage_account.state.name
}

output "github_settings" {
  description = "GitHub variables: AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID, AZURE_PLAN_CLIENT_ID, AZURE_APPLY_CLIENT_ID"
  value = {
    AZURE_TENANT_ID       = data.azurerm_subscription.current.tenant_id
    AZURE_SUBSCRIPTION_ID = data.azurerm_subscription.current.subscription_id
    AZURE_PLAN_CLIENT_ID  = azurerm_user_assigned_identity.github["plan"].client_id
    AZURE_APPLY_CLIENT_ID = azurerm_user_assigned_identity.github["apply"].client_id
  }
}
