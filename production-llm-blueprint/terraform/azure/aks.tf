# Step 05: the Kubernetes cluster.
resource "azurerm_log_analytics_workspace" "main" {
  name                = "${local.prefix}-logs"
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
  tags                = local.tags
}

resource "azurerm_kubernetes_cluster" "main" {
  name                = "${local.prefix}-aks"
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name
  dns_prefix          = local.prefix
  kubernetes_version  = var.kubernetes_version
  sku_tier            = "Standard" # financially backed API server uptime SLA
  tags                = local.tags

  # Patch upgrades and node image updates happen by themselves; minor upgrades stay your decision.
  automatic_upgrade_channel = "patch"
  node_os_upgrade_channel   = "NodeImage"

  # Zero trust at the API server: private, or public only from listed CIDRs, and Entra ID sign-in only.
  private_cluster_enabled = length(var.api_authorized_cidrs) == 0
  dynamic "api_server_access_profile" {
    for_each = length(var.api_authorized_cidrs) > 0 ? [1] : []
    content {
      authorized_ip_ranges = var.api_authorized_cidrs
    }
  }
  local_account_disabled = true
  azure_active_directory_role_based_access_control {
    azure_rbac_enabled     = true
    tenant_id              = data.azurerm_client_config.current.tenant_id
    admin_group_object_ids = var.admin_group_object_ids
  }

  # Workload identity: pods exchange their Kubernetes token for an Entra ID token. No secrets needed.
  oidc_issuer_enabled       = true
  workload_identity_enabled = true

  azure_policy_enabled = true # Azure Policy for Kubernetes (Gatekeeper) audits the baseline
  key_vault_secrets_provider {
    secret_rotation_enabled = true
  }
  oms_agent {
    log_analytics_workspace_id      = azurerm_log_analytics_workspace.main.id
    msi_auth_for_monitoring_enabled = true
  }

  identity {
    type = "SystemAssigned"
  }

  # Manual: this file declares every node pool itself (system, cpu, gpu). Auto turns on node auto
  # provisioning, where AKS picks VM sizes for pending pods, like EKS Auto Mode.
  node_provisioning_profile {
    mode = "Manual"
  }

  # Azure CNI overlay with Cilium: pods get overlay addresses, Cilium enforces NetworkPolicy (step 08).
  network_profile {
    network_plugin      = "azure"
    network_plugin_mode = "overlay"
    network_data_plane  = "cilium"
    network_policy      = "cilium"
    load_balancer_sku   = "standard"
  }

  # The system pool runs only Kubernetes' own add-ons; workloads go to the pools below.
  default_node_pool {
    name                         = "system"
    vm_size                      = var.system_vm_size
    zones                        = local.zones
    vnet_subnet_id               = azurerm_subnet.nodes.id
    only_critical_addons_enabled = true
    auto_scaling_enabled         = true
    min_count                    = 3
    max_count                    = 5
    os_disk_type                 = "Ephemeral"
    max_pods                     = 110
    temporary_name_for_rotation  = "systemtmp"
    upgrade_settings {
      max_surge = "33%"
    }
  }
}

# CPU pool: the agent pods, the gateway and the platform add-ons.
resource "azurerm_kubernetes_cluster_node_pool" "cpu" {
  name                  = "cpu"
  kubernetes_cluster_id = azurerm_kubernetes_cluster.main.id
  vm_size               = var.cpu_vm_size
  zones                 = local.zones
  vnet_subnet_id        = azurerm_subnet.nodes.id
  mode                  = "User"
  auto_scaling_enabled  = true
  min_count             = local.prod ? 3 : 1
  max_count             = local.prod ? 30 : 5
  os_disk_type          = "Ephemeral"
  max_pods              = 110
  node_labels           = { workload = "cpu" }
  tags                  = local.tags
  upgrade_settings {
    max_surge = "33%"
  }
}

# GPU pool: the self-hosted model. Tainted, so nothing else lands on these expensive nodes.
# AKS installs the NVIDIA driver on GPU sizes; the device plugin is installed in step 06.
resource "azurerm_kubernetes_cluster_node_pool" "gpu" {
  name                  = "gpu"
  kubernetes_cluster_id = azurerm_kubernetes_cluster.main.id
  vm_size               = var.gpu_vm_size
  zones                 = local.zones
  vnet_subnet_id        = azurerm_subnet.nodes.id
  mode                  = "User"
  auto_scaling_enabled  = true
  min_count             = local.prod ? 3 : 0 # dev scales to zero: no GPU bill while nobody uses it
  max_count             = var.gpu_max_nodes
  max_pods              = 30
  node_labels           = { workload = "gpu" }
  node_taints           = ["nvidia.com/gpu=present:NoSchedule"]
  tags                  = local.tags
}

# The cluster's own identity needs to manage load balancers in our subnet.
resource "azurerm_role_assignment" "aks_network" {
  scope                = azurerm_subnet.nodes.id
  role_definition_name = "Network Contributor"
  principal_id         = azurerm_kubernetes_cluster.main.identity[0].principal_id
}

# Nodes pull images from our registry with their kubelet identity. No pull secrets.
resource "azurerm_role_assignment" "aks_acr_pull" {
  scope                = azurerm_container_registry.main.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_kubernetes_cluster.main.kubelet_identity[0].object_id
}
