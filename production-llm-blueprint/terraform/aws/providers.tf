provider "aws" {
  region = var.region

  # Every resource gets these tags, so cost reports and clean-up scripts can find them.
  default_tags {
    tags = local.tags
  }
}
