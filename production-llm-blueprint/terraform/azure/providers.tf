# AzureRM 5.0 no longer registers resource providers for you. Register the ones this root uses once,
# before the first apply (blueprint step 02):
#   for rp in Microsoft.ContainerService Microsoft.ContainerRegistry Microsoft.KeyVault \
#             Microsoft.CognitiveServices Microsoft.OperationalInsights Microsoft.Network \
#             Microsoft.ManagedIdentity Microsoft.Storage Microsoft.Consumption; do
#     az provider register --namespace "$rp"; done
provider "azurerm" {
  features {
    key_vault {
      purge_soft_delete_on_destroy = false # a deleted vault stays recoverable for 90 days
    }
  }
  subscription_id     = var.subscription_id
  storage_use_azuread = true # data-plane calls use Entra ID, not storage account keys
}
