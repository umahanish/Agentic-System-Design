# Step 05: Kubernetes cluster and GPU nodes

[Blueprint](../README.md) · previous: [04 Network](04-network.md) · next: [06 Platform add-ons](06-platform-add-ons.md)

**Goal:** a production Kubernetes cluster in three zones with a private API server, a node pool for the
agent and the platform, and a GPU pool for vLLM that scales to zero in dev.

## Why Kubernetes

The agent is a stateless web service, and the self-hosted model is a GPU server. Kubernetes runs both with
the same tools: rolling deploys, autoscaling, zone spreading, network policy, workload identity. You could
run the agent on a serverless container service instead; you would still want Kubernetes (or a managed
GPU service) for vLLM. One platform for both keeps the team's skills in one place.

## Do it

| | AWS: EKS (`terraform/aws/eks.tf`) | Azure: AKS (`terraform/azure/aks.tf`) | Google Cloud: GKE (`terraform/gcp/gke.tf`) |
|---|---|---|---|
| Version | `1.37` (in standard support until 1 December 2027) | `1.37` (GA October 2026), patch upgrades automatic | Regular release channel picks and patches it |
| Nodes | EKS Auto Mode: AWS runs the nodes and Karpenter | System pool (critical add-ons only), CPU pool, GPU pool | CPU pool, GPU pool (default pool removed) |
| GPU nodes | Karpenter NodePool `gpu` (g6, g6e) in `k8s/overlays/aws/gpu-nodepool.yaml`, limit 12 GPUs | `Standard_NC4as_T4_v3` pool, 0 to 3 in dev | `g2-standard-8` with one `nvidia-l4`, 0 to 2 per zone in dev |
| GPU driver | In the Auto Mode GPU images | AKS installs it on GPU sizes; add the NVIDIA device plugin (step 06) | GKE installs it (`gpu_driver_version = "LATEST"`) |
| API server | Private endpoint; public only from `api_public_cidrs` | Private cluster, or public only from `api_authorized_cidrs` | Private nodes; public endpoint only from `api_authorized_cidrs` |
| Who is admin | EKS access entries from `cluster_admin_arns` (no implicit creator admin) | Entra ID group in `admin_group_object_ids`, local accounts off | IAM roles on the project |
| Secrets in etcd | Encrypted with a KMS key | Platform-managed encryption | Encrypted with your Cloud KMS key |
| Extra safety | Control-plane audit logs | Azure Policy add-on, Cilium network policy | Dataplane V2, Shielded nodes, Binary Authorization |

Every GPU node pool carries the label `workload=gpu` and the taint `nvidia.com/gpu`. The model tier's
patch in `k8s/components/cloud-common` sends vLLM there; nothing else tolerates the taint, so no other pod
lands on a GPU you pay for.

```bash
cd production-llm-blueprint/terraform/aws        # or azure, gcp
cp terraform.tfvars.example terraform.tfvars    # edit it
terraform init -backend-config=backend.hcl
terraform plan -out=tfplan
terraform show -json tfplan > plan.json && python3 ../../tools/plan_gate.py plan.json --environment dev
terraform apply tfplan                           # 15 to 25 minutes
$(terraform output -raw kubeconfig_command)
```

## Check it worked

```bash
kubectl get nodes -L topology.kubernetes.io/zone,workload    # CPU nodes in three zones
kubectl auth can-i '*' '*' --all-namespaces                   # yes for you, as a listed admin
# Start a GPU node on purpose, then let it go away again:
kubectl run gpu-test --image=nvidia/cuda:12.4.1-base-ubuntu22.04 --restart=Never \
  --overrides='{"spec":{"nodeSelector":{"workload":"gpu"},"tolerations":[{"key":"nvidia.com/gpu","operator":"Exists","effect":"NoSchedule"}],"containers":[{"name":"gpu-test","image":"nvidia/cuda:12.4.1-base-ubuntu22.04","command":["nvidia-smi"],"resources":{"limits":{"nvidia.com/gpu":"1"}}}]}}'
kubectl logs -f gpu-test           # nvidia-smi shows one GPU (the node takes a few minutes to start)
kubectl delete pod gpu-test        # the GPU node is removed after it has been empty a while
```

## Common mistakes

- **A public API server open to the world.** Keep it private, or list your own address only.
- **GPU nodes without a taint.** System pods and agent pods then fill the GPU node and you pay GPU prices
  for CPU work.
- **No limit on GPU nodes.** A bug that creates pods in a loop then creates GPU nodes in a loop. The AWS
  NodePool has `limits: nvidia.com/gpu: 12`; the Azure and Google pools have a `max` count.
- **Pinning an old Kubernetes version and forgetting it.** Versions leave support every few months.
  Read the release calendar each quarter.

## Best-practice checklist

- [ ] Three zones; system work separated from app work
- [ ] Private API server; admins listed explicitly; Kubernetes local accounts off where the cloud allows
- [ ] GPU pool tainted, labelled, capped, and at zero in dev
- [ ] Control-plane logs on
- [ ] Upgrade plan: patch versions automatic, minor versions on your schedule after reading the release notes
