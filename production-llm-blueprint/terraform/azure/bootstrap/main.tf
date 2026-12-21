# Step 03: run once, from your own terminal (az login first, as someone who may assign roles). It makes:
#   1. a storage account and container for Terraform state (Entra ID only, versioned)
#   2. the workload resource group for each environment, which the main root (terraform/azure) fills
#   3. two user-assigned identities that trust GitHub's OIDC tokens: "plan" for pull requests and
#      "apply" for the protected environment. GitHub never holds a client secret.
# Least privilege: the pipeline's roles stop at those resource groups. It cannot touch anything else
# in the subscription, and it may hand out only the five roles the main root assigns to workloads.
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

variable "environments" {
  description = "One workload resource group per environment the main root deploys (its environment variable)."
  type        = list(string)
  default     = ["dev"]
}

variable "owner" {
  type    = string
  default = "platform-team"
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

# The main root deploys into these. Making them here keeps the pipeline's roles inside them.
resource "azurerm_resource_group" "workload" {
  for_each = toset(var.environments)
  name     = "${var.name}-${each.key}-rg"
  location = var.location
  tags = {
    project     = var.name
    environment = each.key
    owner       = var.owner
    managed_by  = "terraform-bootstrap"
  }
}

# Both read and write state.
resource "azurerm_role_assignment" "state" {
  for_each             = local.identities
  scope                = azurerm_storage_container.state.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.github[each.key].principal_id
}

# Plan reads the workload resource groups; apply changes them. No role assignment at subscription scope.
resource "azurerm_role_assignment" "plan_reader" {
  for_each             = azurerm_resource_group.workload
  scope                = each.value.id
  role_definition_name = "Reader"
  principal_id         = azurerm_user_assigned_identity.github["plan"].principal_id
}

# Not Contributor: a custom role that covers only the resource types the main root builds, the same list
# as the resource providers you register in step 02. It holds no Microsoft.Authorization write rights;
# role assignments go through the conditioned assignment below.
resource "azurerm_role_definition" "deployer" {
  name              = "${var.name}-deployer"
  scope             = data.azurerm_subscription.current.id
  description       = "Builds the Production LLM Blueprint inside its workload resource groups."
  assignable_scopes = [for rg in azurerm_resource_group.workload : rg.id]

  permissions {
    actions = [
      "Microsoft.Resources/subscriptions/resourceGroups/read",
      "Microsoft.Authorization/*/read",
      "Microsoft.ContainerService/*",
      "Microsoft.ContainerRegistry/*",
      "Microsoft.KeyVault/*",
      "Microsoft.CognitiveServices/*",
      "Microsoft.OperationalInsights/*",
      "Microsoft.OperationsManagement/*",
      "Microsoft.Insights/*",
      "Microsoft.Network/*",
      "Microsoft.ManagedIdentity/*",
      "Microsoft.Storage/*",
      "Microsoft.Consumption/*",
    ]
  }
}

resource "azurerm_role_assignment" "apply_deployer" {
  for_each           = azurerm_resource_group.workload
  scope              = each.value.id
  role_definition_id = azurerm_role_definition.deployer.role_definition_resource_id
  principal_id       = azurerm_user_assigned_identity.github["apply"].principal_id
}

# The main root gives workload identities their roles, so apply may manage role assignments, but only
# for these five roles (an ABAC condition on the assignment). It cannot make anyone Owner.
locals {
  assignable_roles = [
    "AcrPull",
    "Cognitive Services User",
    "Key Vault Secrets User",
    "Network Contributor",
    "Storage Blob Data Reader",
  ]
}

data "azurerm_role_definition" "assignable" {
  for_each = toset(local.assignable_roles)
  name     = each.key
  scope    = data.azurerm_subscription.current.id
}

locals {
  role_guids = join(", ", [for r in data.azurerm_role_definition.assignable : basename(r.role_definition_id)])
  only_assignable_roles = join(" AND ", [
    "((!(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})) OR (@Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${local.role_guids}}))",
    "((!(ActionMatches{'Microsoft.Authorization/roleAssignments/delete'})) OR (@Resource[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${local.role_guids}}))",
  ])
}

resource "azurerm_role_assignment" "apply_rbac_admin" {
  for_each             = azurerm_resource_group.workload
  scope                = each.value.id
  role_definition_name = "Role Based Access Control Administrator"
  principal_id         = azurerm_user_assigned_identity.github["apply"].principal_id
  condition_version    = "2.0"
  condition            = local.only_assignable_roles
}

output "workload_resource_groups" {
  value = { for env, rg in azurerm_resource_group.workload : env => rg.name }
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
