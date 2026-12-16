# Which cloud? A guide for the agent you just designed

[Back to the visual journey](README.md)

The architecture from [phase 3](README.md#phase-3-design) does not change from cloud to cloud. Only
the product names change. So choose the cloud from two facts, in this order:

1. **Where must the regulated data, and the model that reads it, run?** This is a legal fact. It removes
   options before anything else.
2. **Where do your identity, data and skills already live?** This is a cost fact. The cloud your team
   already runs well is usually the cheapest and safest one.

Price lists, GPU stock and model availability change every month. Everything here was checked on
**16 December 2026**. Check it again before you decide, and write the decision as an ADR
([template](../templates/adr.md)).

## The decision in one picture

![Which cloud: a decision tree](images/10-cloud-decision.png)

| Question | If yes | If no |
|---|---|---|
| Must regulated data stay in the country? | You need an in-country region or your own data centre. The model that reads that data must be in-country too | Choose the region for latency and law |
| Is the managed model offered in that region? | Use it for that data | Self-host an open-weight model in-country for that data, and send only redacted turns to the managed model. This is Brightly Bank's hybrid design ([ADR-001](../worked-example/02-business-case.md)) |
| Do you already run one cloud well? | Start there | Choose by the strengths in the table below |

## The same building blocks on each cloud

![The same architecture on each cloud](images/11-cloud-map.png)

The table under this line is made by [`tools/gen_journey.py`](../tools/gen_journey.py), from the same
data as the picture. Edit the script, not the table.

<!-- cloud-table:start -->
| Building block | AWS | Azure | Google Cloud | On-prem or private |
|---|---|---|---|---|
| **Region in Qatar** | None (nearest: Bahrain, UAE) | Qatar Central (Doha) | Doha (me-central1) | Your data centre |
| **Edge, WAF, DDoS** | CloudFront, AWS WAF, Shield | Front Door with WAF | Cloud Load Balancing, Cloud Armor | F5 or NGINX with a WAF |
| **API gateway** | Amazon API Gateway | API Management | Apigee or API Gateway | Kong or NGINX |
| **Kubernetes** | EKS | AKS | GKE | OpenShift or RKE2 |
| **GPU serving (open-weight)** | EKS GPU node group, vLLM | AKS GPU node pool, vLLM | GKE GPU node pool, vLLM | Your GPU servers, vLLM |
| **Managed Claude** | Amazon Bedrock | Microsoft Foundry | Vertex AI | Claude API through your egress, or none |
| **Container registry** | ECR | Azure Container Registry | Artifact Registry | Harbor |
| **Secrets and keys** | Secrets Manager, KMS | Key Vault | Secret Manager, Cloud KMS | HashiCorp Vault, an HSM |
| **Customer identity** | Cognito or the bank's IdP | Entra External ID or the bank's IdP | Identity Platform or the bank's IdP | Keycloak or the bank's IdP |
| **Workload identity** | EKS Pod Identity | Entra Workload ID | GKE Workload Identity | SPIFFE and SPIRE |
| **Session store and cache** | ElastiCache, DynamoDB | Azure Managed Redis, Cosmos DB | Memorystore, Firestore | Redis, PostgreSQL |
| **Vector search** | OpenSearch or pgvector | Azure AI Search or pgvector | Vertex AI Vector Search or pgvector | pgvector, Qdrant or Milvus |
| **Observability** | CloudWatch, X-Ray | Azure Monitor, Application Insights | Cloud Monitoring, Cloud Trace | Prometheus, Grafana, Tempo |
| **GitOps delivery** | Argo CD on EKS | Argo CD or Flux on AKS | Argo CD on GKE | Argo CD |
<!-- cloud-table:end -->

## Each option: when it fits, and when it does not

| Option | Pick it when | Think twice when | Managed Claude |
|---|---|---|---|
| **AWS** | Your company is AWS-first: IAM, VPCs and EKS skills are already there. You want the widest choice of GPU instance types | Data must stay in Qatar: AWS has no Qatar region today. The nearest are Bahrain (`me-south-1`) and the UAE (`me-central-1`) | Amazon Bedrock |
| **Azure** | Your staff identities are in Entra ID and Microsoft 365. You need a region in Qatar: Qatar Central (Doha) | The managed Claude you want is not in your region: check Microsoft Foundry's regions first | Microsoft Foundry |
| **Google Cloud** | Your data is in BigQuery, or your team is strong at Kubernetes (GKE). You need a region in Qatar: Doha (`me-central1`, 3 zones) | Your model must be in-country: check which Claude models Vertex AI serves in that region | Vertex AI |
| **On-prem or private cloud** | Rules say air-gapped or sovereign. GPU use is high and steady all year, so owning beats renting (use the break-even from [lab 2](../labs/README.md)) | You do not have people to run GPUs, Kubernetes and upgrades every day. A private cloud has no "managed" anything: you are the provider | The Claude API through your own egress gateway, or none |

Three rules that hold on every cloud:

- **Keep the design portable.** vLLM, Argo CD, Kyverno, OpenTelemetry and pgvector run on all four.
  The managed services in the table are swaps behind the same interfaces.
- **Use one cloud unless you can name the reason for two.** Two clouds double the identity, network and
  on-call work. "Residency for 5% of turns" is a reason. "No lock-in" alone usually is not.
- **Check GPU quota before you sign.** A region can list a GPU type and still have none for you. Ask
  for the quota in writing, for the number of replicas that your [capacity model](../templates/capacity-and-cost.md) gives.

## For Qatar: the bank's choice, step by step

Brightly Bank is the course's made-up bank. Its numbers are in the [worked example](../worked-example/README.md).

| Step | The bank's answer | Why |
|---|---|---|
| Regulated data? | Yes. About 5% of turns carry card data, which must stay in Qatar | The PII router in [phase 5](README.md#phase-5-development) finds these turns |
| Managed Claude in Qatar? | No. Anthropic's regional list (US, EU, Asia-Pacific, and Canada on Bedrock) has no Middle East region | So the card-data turns go to a self-hosted open-weight model in-country: 3 zone-safe vLLM replicas |
| In-country region? | Azure Qatar Central or Google Cloud Doha, or the bank's own data centre | AWS has no Qatar region |
| Existing estate? | The bank's staff use Microsoft 365 and Entra ID | Azure is the shorter path. Google Cloud Doha is the fallback if GPU quota is short |
| The other 95% of turns | Redacted, then sent to Claude through the enterprise API with about 67 million tokens a minute of quota | Best quality per dollar for turns with no card data ([break-even](../worked-example/02-business-case.md)) |

This is a teaching example, not advice for a real bank. A real decision needs the bank's own lawyers and
its regulator.

## For students: practise the decision

1. Take your capstone agent. Write one sentence: which data, if any, must stay in which country?
2. Walk the decision picture with that sentence. Write down where you end.
3. Fill one ADR with the option you chose, two options you rejected, and the reason for each.
4. Find one fact in the table that you would check again before you sign, and say who you would ask.

## For trainers: run it as a 30-minute exercise

- Give each group a different country and estate: "Qatar, Microsoft shop", "Germany, AWS shop", "a
  defence customer, no internet". Ten minutes to walk the picture and write an ADR.
- Each group reads its ADR aloud in one minute. The others ask: "What fact would change your answer?"
- Watch for groups who choose by habit ("we always use X") and skip the residency question. Send them
  back to the first box.
- The point to land: the architecture stayed the same in every group. Only the names in the table moved.

## Sources (checked 16 December 2026)

- [AWS regions and availability zones](https://aws.amazon.com/about-aws/global-infrastructure/regions_az/): Bahrain and UAE regions, no Qatar region
- [Microsoft opens its first datacenter region in Qatar (31 August 2022)](https://news.microsoft.com/en-xm/2022/08/31/microsoft-opens-first-global-datacenter-region-in-qatar-bringing-new-opportunities-for-a-cloud-first-economy/)
- [Google Cloud: the Doha region is now open (2023)](https://cloud.google.com/blog/products/infrastructure/new-doha-google-cloud-region-is-now-open): `me-central1`, 3 zones
- [Claude: deploy Claude wherever you are (regional compliance)](https://claude.com/regional-compliance): regions on Amazon Bedrock, Google Vertex AI and Microsoft Foundry

The full list, with what was not tested, is in [sources.md](../sources.md).
