terraform {
  # 1.10 or newer: the S3 backend locks state with a lock file (use_lockfile), no DynamoDB table needed.
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # Partial backend: the bucket comes from `terraform init -backend-config=backend.hcl`.
  # Create the bucket first with ./bootstrap (step 03). See backend.hcl.example.
  backend "s3" {}
}
