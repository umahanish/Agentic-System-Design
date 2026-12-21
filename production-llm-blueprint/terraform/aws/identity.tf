# Step 07 and 08: workload identity. Pods get short-lived AWS credentials through EKS Pod Identity.
# No access keys exist anywhere: not in Git, not in a Secret, not in the image.

data "aws_iam_policy_document" "pod_identity_trust" {
  statement {
    actions = ["sts:AssumeRole", "sts:TagSession"]
    principals {
      type        = "Service"
      identifiers = ["pods.eks.amazonaws.com"]
    }
  }
}

# --- The banking agent: may call Claude on Bedrock and the Bedrock guardrail, nothing else. ---
data "aws_iam_policy_document" "agent" {
  statement {
    sid     = "ClaudeOnBedrockMantle"
    actions = ["bedrock-mantle:CreateInference"]
    # The Bedrock docs ask you to scope this to the allowed model ARNs. Find them in the Bedrock console
    # (model access) and replace "*" before production; keep the list in bedrock_model_ids in step with it.
    resources = ["*"]
  }
  statement {
    sid       = "ApplyOurGuardrailOnly"
    actions   = ["bedrock:ApplyGuardrail"]
    resources = [aws_bedrock_guardrail.bank.guardrail_arn]
  }
}

resource "aws_iam_role" "agent" {
  name               = "${local.prefix}-agent"
  assume_role_policy = data.aws_iam_policy_document.pod_identity_trust.json
}

resource "aws_iam_role_policy" "agent" {
  name   = "bedrock"
  role   = aws_iam_role.agent.id
  policy = data.aws_iam_policy_document.agent.json
}

resource "aws_eks_pod_identity_association" "agent" {
  cluster_name    = module.eks.cluster_name
  namespace       = var.agent_namespace
  service_account = "agent"
  role_arn        = aws_iam_role.agent.arn
}

# --- The model server: may read model weights from the bucket, nothing else. ---
data "aws_iam_policy_document" "vllm" {
  statement {
    actions   = ["s3:GetObject", "s3:ListBucket"]
    resources = [aws_s3_bucket.models.arn, "${aws_s3_bucket.models.arn}/*"]
  }
  statement {
    actions   = ["kms:Decrypt"]
    resources = [aws_kms_key.platform.arn]
  }
}

resource "aws_iam_role" "vllm" {
  name               = "${local.prefix}-vllm"
  assume_role_policy = data.aws_iam_policy_document.pod_identity_trust.json
}

resource "aws_iam_role_policy" "vllm" {
  name   = "model-weights"
  role   = aws_iam_role.vllm.id
  policy = data.aws_iam_policy_document.vllm.json
}

resource "aws_eks_pod_identity_association" "vllm" {
  cluster_name    = module.eks.cluster_name
  namespace       = var.model_namespace
  service_account = "vllm"
  role_arn        = aws_iam_role.vllm.arn
}

# --- External Secrets Operator: may read only this environment's secrets. ---
data "aws_iam_policy_document" "external_secrets" {
  statement {
    actions   = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"]
    resources = [aws_secretsmanager_secret.vllm_api_key.arn]
  }
  statement {
    actions   = ["kms:Decrypt"]
    resources = [aws_kms_key.platform.arn]
  }
}

resource "aws_iam_role" "external_secrets" {
  name               = "${local.prefix}-external-secrets"
  assume_role_policy = data.aws_iam_policy_document.pod_identity_trust.json
}

resource "aws_iam_role_policy" "external_secrets" {
  name   = "read-secrets"
  role   = aws_iam_role.external_secrets.id
  policy = data.aws_iam_policy_document.external_secrets.json
}

resource "aws_eks_pod_identity_association" "external_secrets" {
  cluster_name    = module.eks.cluster_name
  namespace       = "external-secrets"
  service_account = "external-secrets"
  role_arn        = aws_iam_role.external_secrets.arn
}
