# Step 04: Network

[Blueprint](../README.md) · previous: [03 Terraform state](03-terraform-state-and-pipeline-sign-in.md) · next: [05 Kubernetes cluster](05-kubernetes-cluster.md)

**Goal:** nodes with no public addresses, outbound traffic through one controlled path, cloud services
reached privately, and a record of every connection.

## Why

The network is the first layer of zero trust, not the last. Private nodes cannot be reached from the
internet even if a firewall rule is wrong. Private endpoints keep traffic to the registry, the key vault
and the model API off the internet. Flow logs are how you answer "what did that pod talk to?" in an
incident.

## Do it

| | AWS (`terraform/aws/network.tf`) | Azure (`terraform/azure/network.tf`) | Google Cloud (`terraform/gcp/network.tf`) |
|---|---|---|---|
| Address space | VPC `10.40.0.0/16`, three private, three public, three intra subnets | VNet `10.50.0.0/16`, a node subnet and a private-endpoint subnet | VPC with a node subnet and secondary ranges for pods and services |
| Pod addresses | VPC addresses (EKS Auto Mode's VPC CNI) | Overlay addresses (Azure CNI overlay) | Secondary range (VPC-native) |
| Outbound | NAT gateway (one in dev, one per zone in prod) | Load balancer outbound | Cloud NAT |
| Private access to services | Private subnets; add VPC endpoints for ECR, S3 and Bedrock as you harden | Private endpoints and private DNS for ACR, Key Vault, Content Safety, Blob | Private Google Access on the subnet |
| Connection records | VPC flow logs to CloudWatch, 30 days | NSG flow logs or VNet flow logs (add as you harden) | Subnet flow logs |

Plan the address space before you apply: pods use far more addresses than nodes, and a too-small range
is hard to change later.

## Check it worked

```bash
terraform output                         # the network ids
# AWS: no node has a public IP
aws ec2 describe-instances --filters Name=tag:project,Values=brightly-llm \
  --query 'Reservations[].Instances[].PublicIpAddress'
# Azure: the registry name resolves to a private address from inside the VNet (run from a pod later)
# Google Cloud: the subnet has Private Google Access on
gcloud compute networks subnets describe brightly-llm-dev-nodes --region me-central1 \
  --format='value(privateIpGoogleAccess)'
```

## Common mistakes

- **One NAT gateway in prod.** If its zone fails, every node loses outbound traffic. Dev uses one to save
  money; prod sets `single_nat_gateway = false`.
- **Private endpoints without private DNS.** The name still resolves to the public address and traffic
  leaves the network. The Azure root links a private DNS zone to the VNet for each endpoint.
- **A pod range that overlaps the office network or another VNet.** You cannot peer them later.

## Best-practice checklist

- [ ] Nodes in private subnets, no public IPs
- [ ] Egress through NAT, then (as you harden) through an egress firewall with an allow-list
- [ ] Private endpoints or private access for registry, secrets, storage and the model API
- [ ] Flow logs on, with a retention you chose
- [ ] Address plan written down, with room for the pods of step 14's maximum
