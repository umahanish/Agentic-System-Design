# Step 05: the Kubernetes cluster. EKS Auto Mode runs the nodes, the VPC CNI, CoreDNS, kube-proxy,
# the EBS CSI driver, the load balancer controller and Pod Identity for you, and scales nodes with Karpenter.
# GPU nodes come from a Karpenter NodePool in k8s/overlays/aws/gpu-nodepool.yaml (step 09).
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 21.0"

  name               = local.prefix
  kubernetes_version = var.kubernetes_version

  # Zero trust starts at the API server: private endpoint always, public only from listed CIDRs.
  endpoint_private_access      = true
  endpoint_public_access       = length(var.api_public_cidrs) > 0
  endpoint_public_access_cidrs = var.api_public_cidrs

  # Nobody gets admin by accident: list the admins explicitly in access_entries.
  enable_cluster_creator_admin_permissions = false
  access_entries = {
    for i, arn in var.cluster_admin_arns : "admin-${i}" => {
      principal_arn = arn
      policy_associations = {
        admin = {
          policy_arn   = "arn:aws:eks::aws:cluster-access-policy/AmazonEKSClusterAdminPolicy"
          access_scope = { type = "cluster" }
        }
      }
    }
  }

  compute_config = {
    enabled    = true
    node_pools = ["system", "general-purpose"]
  }

  vpc_id                   = module.vpc.vpc_id
  subnet_ids               = module.vpc.private_subnets
  control_plane_subnet_ids = module.vpc.intra_subnets

  # Control-plane audit logs: every kubectl call, who made it, and whether it was allowed.
  enabled_log_types = ["api", "audit", "authenticator"]

  # Kubernetes Secrets are encrypted with a KMS key the module creates (envelope encryption).
  encryption_config = {
    resources = ["secrets"]
  }
}
