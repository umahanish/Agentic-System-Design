# Registries, model storage, secrets and the key that encrypts them (steps 08 and 11).

resource "aws_kms_key" "platform" {
  description             = "${local.prefix}: images, model weights and secrets"
  enable_key_rotation     = true
  deletion_window_in_days = local.prod ? 30 : 7
  # No key policy here: AWS's default policy gives this account control of the key, and the services
  # get access only through the IAM policies in identity.tf.
}

resource "aws_kms_alias" "platform" {
  name          = "alias/${local.prefix}-platform"
  target_key_id = aws_kms_key.platform.key_id
}

# One repository per image. Immutable tags: a tag can never point at a different image later,
# and the cluster deploys by digest anyway (step 13).
resource "aws_ecr_repository" "images" {
  for_each             = toset(["agent-banking", "bank-model"])
  name                 = "${var.name}/${each.key}"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = !local.prod

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "KMS"
    kms_key         = aws_kms_key.platform.arn
  }
}

resource "aws_ecr_lifecycle_policy" "images" {
  for_each   = aws_ecr_repository.images
  repository = each.value.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the last 30 images"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 30 }
      action       = { type = "expire" }
    }]
  })
}

# Model artefacts: base weights, LoRA adapters, eval reports and model cards (step 11).
resource "aws_s3_bucket" "models" {
  bucket        = "${local.prefix}-models-${data.aws_caller_identity.current.account_id}"
  force_destroy = !local.prod
}

# Access logs go to their own bucket (logging.tf), so the trail survives a change to this one.
resource "aws_s3_bucket_logging" "models" {
  bucket        = aws_s3_bucket.models.id
  target_bucket = aws_s3_bucket.access_logs.id
  target_prefix = "models/"
}

resource "aws_s3_bucket_ownership_controls" "models" {
  bucket = aws_s3_bucket.models.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_public_access_block" "models" {
  bucket                  = aws_s3_bucket.models.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "models" {
  bucket = aws_s3_bucket.models.id
  versioning_configuration {
    status = "Enabled" # every model version stays recoverable; the registry points at version ids
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "models" {
  bucket = aws_s3_bucket.models.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.platform.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "models" {
  bucket = aws_s3_bucket.models.id
  rule {
    id     = "old-versions"
    status = "Enabled"
    filter {}
    noncurrent_version_expiration {
      noncurrent_days = 90
    }
    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}

data "aws_iam_policy_document" "models_bucket" {
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [aws_s3_bucket.models.arn, "${aws_s3_bucket.models.arn}/*"]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "models" {
  bucket = aws_s3_bucket.models.id
  policy = data.aws_iam_policy_document.models_bucket.json
}

# The secret exists here; its value never does. Set it once from your terminal:
#   aws secretsmanager put-secret-value --secret-id <name> --secret-string "$(openssl rand -hex 32)"
# so it never lands in Terraform state or in Git.
resource "aws_secretsmanager_secret" "vllm_api_key" {
  name                    = "${local.prefix}/vllm-api-key"
  kms_key_id              = aws_kms_key.platform.arn
  recovery_window_in_days = local.prod ? 30 : 0
}
