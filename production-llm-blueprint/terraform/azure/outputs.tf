output "cluster_name" {
  value = azurerm_kubernetes_cluster.main.name
}

output "kubeconfig_command" {
  value = "az aks get-credentials -g ${data.azurerm_resource_group.main.name} -n ${azurerm_kubernetes_cluster.main.name} && kubelogin convert-kubeconfig -l azurecli"
}

output "registry" {
  value = azurerm_container_registry.main.login_server
}

output "key_vault_uri" {
  value = azurerm_key_vault.main.vault_uri
}

output "workload_client_ids" {
  description = "Put each client id on its service account: azure.workload.identity/client-id (k8s/overlays/azure)."
  value       = { for k, v in azurerm_user_assigned_identity.workload : k => v.client_id }
}

output "content_safety_endpoint" {
  value = azurerm_cognitive_account.content_safety.endpoint
}

output "models_storage_account" {
  value = azurerm_storage_account.models.name
}
