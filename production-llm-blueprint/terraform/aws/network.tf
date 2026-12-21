# Step 04: the network. Nodes live in private subnets; only load balancers sit in public ones.
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 6.0"

  name = local.prefix
  cidr = var.vpc_cidr
  azs  = local.azs

  # /20 private subnets: room for many pods per node (Auto Mode gives each pod a VPC address).
  private_subnets = [for i in range(3) : cidrsubnet(var.vpc_cidr, 4, i)]
  public_subnets  = [for i in range(3) : cidrsubnet(var.vpc_cidr, 8, 48 + i)]
  intra_subnets   = [for i in range(3) : cidrsubnet(var.vpc_cidr, 8, 52 + i)] # control-plane ENIs, no internet

  enable_nat_gateway     = true
  single_nat_gateway     = var.single_nat_gateway
  one_nat_gateway_per_az = !var.single_nat_gateway

  # Flow logs: who talked to whom. You need them for incident response, not just for audits.
  # The role and policy names start with the project name, because the pipeline may only manage those.
  enable_flow_log                                 = true
  create_flow_log_cloudwatch_log_group            = true
  create_flow_log_cloudwatch_iam_role             = true
  flow_log_cloudwatch_log_group_retention_in_days = 30
  vpc_flow_log_iam_role_name                      = "${local.prefix}-vpc-flow-log"
  vpc_flow_log_iam_policy_name                    = "${local.prefix}-vpc-flow-log"

  # Tags the AWS load balancer integration uses to find subnets.
  public_subnet_tags  = { "kubernetes.io/role/elb" = 1 }
  private_subnet_tags = { "kubernetes.io/role/internal-elb" = 1 }
}
