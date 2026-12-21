data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {}

locals {
  prefix = "${var.name}-${var.environment}"
  prod   = var.environment == "prod"

  # Three zones: losing one still leaves two thirds of the capacity (blueprint step 14).
  azs = slice(data.aws_availability_zones.available.names, 0, 3)

  tags = {
    project     = var.name
    environment = var.environment
    owner       = var.owner
    managed_by  = "terraform"
    blueprint   = "production-llm-blueprint"
  }
}
