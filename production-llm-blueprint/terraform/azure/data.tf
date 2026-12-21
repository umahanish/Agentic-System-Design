# Registry, secrets, model storage and the managed guardrail service (steps 08, 10 and 11).

resource "azurerm_container_registry" "main" {
  name                = "${local.compact}acr"
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name
  sku                 = "Premium" # private endpoints, zone redundancy, retention
  admin_enabled       = false     # no shared username and password: Entra ID only
  # Hosted CI runners push over the internet in dev. In prod, push from runners inside the VNet.
  public_network_access_enabled = !local.prod
  zone_redundancy_enabled       = true
  tags                          = local.tags

  identity {
    type = "SystemAssigned" # lets the service reach a customer-managed key later
  }
}

resource "azurerm_key_vault" "main" {
  name                       = "${local.compact}-kv"
  location                   = data.azurerm_resource_group.main.location
  resource_group_name        = data.azurerm_resource_group.main.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  purge_protection_enabled   = true
  soft_delete_retention_days = 90
  tags                       = local.tags

  network_acls {
    default_action = "Deny"
    bypass         = "AzureServices"
    ip_rules       = var.api_authorized_cidrs # so you can set secret values from your own machine
  }
}

resource "azurerm_storage_account" "models" {
  name                              = "${local.compact}models"
  location                          = data.azurerm_resource_group.main.location
  resource_group_name               = data.azurerm_resource_group.main.name
  account_tier                      = "Standard"
  account_replication_type          = "ZRS"
  min_tls_version                   = "TLS1_2"
  shared_access_key_enabled         = false # Entra ID only, no account keys
  public_network_access             = "Disabled"
  allow_nested_items_to_be_public   = false
  infrastructure_encryption_enabled = true
  tags                              = local.tags

  blob_properties {
    versioning_enabled = true # every model version stays recoverable
    delete_retention_policy {
      days = 30
    }
  }

  identity {
    type = "SystemAssigned" # lets the service reach a customer-managed key later
  }
}

# Access logs for the model files: every read, write and delete, with the identity that did it (step 15).
resource "azurerm_monitor_diagnostic_setting" "models_blob" {
  name                       = "access-logs"
  target_resource_id         = "${azurerm_storage_account.models.id}/blobServices/default"
  log_analytics_workspace_id = azurerm_log_analytics_workspace.main.id

  dynamic "enabled_log" {
    for_each = ["StorageRead", "StorageWrite", "StorageDelete"]
    content {
      category = enabled_log.value
    }
  }
}

resource "azurerm_storage_container" "models" {
  name                  = "models"
  storage_account_id    = azurerm_storage_account.models.id
  container_access_type = "private"
}

# Azure AI Content Safety: Prompt Shields and harm categories (step 10). Entra ID only, private only.
resource "azurerm_cognitive_account" "content_safety" {
  name                          = "${local.prefix}-safety"
  location                      = data.azurerm_resource_group.main.location
  resource_group_name           = data.azurerm_resource_group.main.name
  kind                          = "ContentSafety"
  sku_name                      = "S0"
  custom_subdomain_name         = "${local.prefix}-safety" # needed for Entra ID tokens
  local_auth_enabled            = false
  public_network_access_enabled = false
  tags                          = local.tags

  identity {
    type = "SystemAssigned"
  }

  network_acls {
    default_action = "Deny"
  }
}
