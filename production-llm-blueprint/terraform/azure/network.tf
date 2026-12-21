# Step 04: the network. Nodes and private endpoints get their own subnets.
resource "azurerm_virtual_network" "main" {
  name                = "${local.prefix}-vnet"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  address_space       = [var.vnet_cidr]
  tags                = local.tags
}

resource "azurerm_subnet" "nodes" {
  name                 = "aks-nodes"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = [cidrsubnet(var.vnet_cidr, 4, 0)]
}

resource "azurerm_subnet" "endpoints" {
  name                 = "private-endpoints"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = [cidrsubnet(var.vnet_cidr, 8, 16)]
}

resource "azurerm_network_security_group" "nodes" {
  name                = "${local.prefix}-nodes-nsg"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.tags
}

resource "azurerm_subnet_network_security_group_association" "nodes" {
  subnet_id                 = azurerm_subnet.nodes.id
  network_security_group_id = azurerm_network_security_group.nodes.id
}

resource "azurerm_network_security_group" "endpoints" {
  name                = "${local.prefix}-endpoints-nsg"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.tags
}

resource "azurerm_subnet_network_security_group_association" "endpoints" {
  subnet_id                 = azurerm_subnet.endpoints.id
  network_security_group_id = azurerm_network_security_group.endpoints.id
}

# Private DNS, so that names such as myregistry.azurecr.io resolve to private addresses inside the VNet.
resource "azurerm_private_dns_zone" "zones" {
  for_each = {
    acr       = "privatelink.azurecr.io"
    vault     = "privatelink.vaultcore.azure.net"
    cognitive = "privatelink.cognitiveservices.azure.com"
    blob      = "privatelink.blob.core.windows.net"
  }
  name                = each.value
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "zones" {
  for_each              = azurerm_private_dns_zone.zones
  name                  = "${each.key}-link"
  resource_group_name   = azurerm_resource_group.main.name
  private_dns_zone_name = each.value.name
  virtual_network_id    = azurerm_virtual_network.main.id
}

locals {
  # target resource id, sub-resource name, DNS zone key
  private_endpoints = {
    acr       = { id = azurerm_container_registry.main.id, sub = "registry", zone = "acr" }
    vault     = { id = azurerm_key_vault.main.id, sub = "vault", zone = "vault" }
    cognitive = { id = azurerm_cognitive_account.content_safety.id, sub = "account", zone = "cognitive" }
    blob      = { id = azurerm_storage_account.models.id, sub = "blob", zone = "blob" }
  }
}

resource "azurerm_private_endpoint" "services" {
  for_each            = local.private_endpoints
  name                = "${local.prefix}-${each.key}-pe"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  subnet_id           = azurerm_subnet.endpoints.id
  tags                = local.tags

  private_service_connection {
    name                           = "${each.key}-connection"
    private_connection_resource_id = each.value.id
    subresource_names              = [each.value.sub]
    is_manual_connection           = false
  }

  private_dns_zone_group {
    name                 = "default"
    private_dns_zone_ids = [azurerm_private_dns_zone.zones[each.value.zone].id]
  }
}
