output "cluster_name" {
  value = module.eks.cluster_name
}

output "kubeconfig_command" {
  description = "Run this to point kubectl at the cluster."
  value       = "aws eks update-kubeconfig --region ${var.region} --name ${module.eks.cluster_name}"
}

output "image_repositories" {
  value = { for k, r in aws_ecr_repository.images : k => r.repository_url }
}

output "models_bucket" {
  value = aws_s3_bucket.models.bucket
}

output "guardrail" {
  description = "Put these in the agent config: GUARDRAIL_ID and GUARDRAIL_VERSION."
  value = {
    id      = aws_bedrock_guardrail.bank.guardrail_id
    version = aws_bedrock_guardrail_version.bank.version
  }
}

output "vllm_api_key_secret" {
  value = aws_secretsmanager_secret.vllm_api_key.name
}

output "bedrock_endpoint" {
  value = "https://bedrock-mantle.${var.region}.api.aws/anthropic"
}

output "agent_settings" {
  description = "Values for the agent's ConfigMap on AWS (k8s/overlays/aws)."
  value = {
    LLM_PROVIDER      = "bedrock"
    AWS_REGION        = var.region
    AGENT_MODEL       = var.bedrock_model_ids[0]
    FAST_MODEL        = var.bedrock_model_ids[length(var.bedrock_model_ids) - 1]
    GUARDRAIL_ID      = aws_bedrock_guardrail.bank.guardrail_id
    GUARDRAIL_VERSION = aws_bedrock_guardrail_version.bank.version
  }
}
