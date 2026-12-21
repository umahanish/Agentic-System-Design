# Steps 07 and 08: one user-assigned identity per workload, trusted only for one Kubernetes
# service account in one namespace of this cluster.
locals {
  workloads = {
    agent            = { namespace = var.agent_namespace, service_account = "agent" }
    vllm             = { namespace = var.model_namespace, service_account = "vllm" }
    external-secrets = { namespace = "external-secrets", service_account = "external-secrets" }
  }
}

resource "azurerm_user_assigned_identity" "workload" {
  for_each            = local.workloads
  name                = "${local.prefix}-${each.key}"
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name
  tags                = local.tags
}

resource "azurerm_federated_identity_credential" "workload" {
  for_each                  = local.workloads
  name                      = "${each.key}-aks"
  user_assigned_identity_id = azurerm_user_assigned_identity.workload[each.key].id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = azurerm_kubernetes_cluster.main.oidc_issuer_url
  subject                   = "system:serviceaccount:${each.value.namespace}:${each.value.service_account}"
}

# The agent may call Content Safety (Prompt Shields) with its Entra ID token, and Claude in Foundry.
resource "azurerm_role_assignment" "agent_content_safety" {
  scope                = azurerm_cognitive_account.content_safety.id
  role_definition_name = "Cognitive Services User"
  principal_id         = azurerm_user_assigned_identity.workload["agent"].principal_id
}

# The pipeline may assign roles only inside the workload resource group (step 03). Keep the Foundry
# resource in that group, or ask its owner to make this assignment if it lives somewhere else.
resource "azurerm_role_assignment" "agent_foundry" {
  count                = var.foundry_account_id == "" ? 0 : 1
  scope                = var.foundry_account_id
  role_definition_name = "Cognitive Services User"
  principal_id         = azurerm_user_assigned_identity.workload["agent"].principal_id
}

# The model server may read model weights; External Secrets may read secrets. Nothing else.
resource "azurerm_role_assignment" "vllm_models" {
  scope                = azurerm_storage_account.models.id
  role_definition_name = "Storage Blob Data Reader"
  principal_id         = azurerm_user_assigned_identity.workload["vllm"].principal_id
}

resource "azurerm_role_assignment" "eso_secrets" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.workload["external-secrets"].principal_id
}
