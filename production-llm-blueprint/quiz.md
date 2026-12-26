# Quiz: Production LLM Blueprint

36 questions. The step each one tests is in brackets. Answers are at the end.

1. A team wants a model that "knows our products". What do you try first, second and third, and what decides when to stop? [01]
2. Give one good and one weak reason to self-host an open-weight model next to a managed one. [01]
3. Why one account, subscription or project per environment, and not one for all? [02]
4. A budget alert fires at 100%. What has it prevented? [02]
5. Why ask for GPU quota before you write the Terraform for the GPU pool? [02, 14]
6. What does Terraform's state file record, and what three problems does remote state with locking solve? [03]
7. A pipeline uses an IAM role whose trust policy checks only the token's audience. What can go wrong? [03]
8. Why two pipeline identities, "plan" and "apply"? [03]
9. Name three things the plan gate blocks in prod that a reviewer could miss in a long plan. [03, lab 2]
10. Why do the nodes have no public IP addresses, and how do they still pull images and call the model API? [04]
11. Why does every GPU node pool carry a taint, and what goes wrong without one? [05]
12. How does the dev GPU pool cost nothing at night on each cloud? [05]
13. Why install Kyverno policies only after the Kyverno controller, and why start a new policy in Audit? [06]
14. The agent checks the token even though the gateway already did. Why? [07]
15. "Show me the balance of account 123." How does the agent make sure it reads only the signed-in customer's account? [07, lab 3]
16. Why does a transfer over the limit get "deny:limit" and not "step-up"? [lab 3]
17. What is workload identity, and what does it replace? Name it on each cloud. [07]
18. NetworkPolicy and an Istio AuthorizationPolicy both protect vLLM. What does each one decide? [08]
19. Why must meshed namespaces in Istio ambient mode allow port 15008 in their NetworkPolicies? [08]
20. A learned least-privilege policy allows a debug pod. What does that teach about learning policies from traffic? [lab 4]
21. Why are model weights baked into a signed image and deployed by digest? [09, 11]
22. Name the managed guardrail on each cloud and the response field that means "block". [10, lab 5]
23. What is indirect prompt injection, and which field of Prompt Shields catches it? [10]
24. The guardrail service times out. What does the agent do, and who decides otherwise? [10, lab 5]
25. What is in the "model bundle", and why version it as one thing? [11]
26. Why does `check_dataset.py` fail when an eval prompt appears in the training data? [11]
27. 20 out of 20 safety cases passed. Why is that not proof of 100%, and what do you do about it? [12, lab 6]
28. When may an LLM judge gate a release? [12]
29. 1 million customers: why is the quota for tokens a minute often the first limit you hit, and what are the three levers? [14]
30. Why does vLLM scale on requests waiting and not on CPU or GPU use, and what does a long cold start force you to do? [14, lab 8]

31. In one meeting "use the cloud-native AI services" means Bedrock and Foundry; in another it means vLLM on Kubernetes. How does this guide name each, and why write it in the ADR? [AI services]
32. Give two facts that justify running a component cloud-native, and one reason that on its own does not. [AI services]
33. A model is offered "in your region". Why is that not yet an answer for regulated data on any of the three clouds? [AI services]
34. Lab 9 shows self-hosting far cheaper than Claude at Brightly's volume. Why does Brightly keep Claude for the redacted turns, and what would change that? [AI services, lab 9]
35. Name four levers that lower a managed model's monthly bill before you consider self-hosting. [AI services]
36. Why can Claude never be a cloud-native component, and what does that mean for an exit plan? [AI services]

## Answers

1. Prompt, then retrieval (RAG), then a fine-tuned adapter. Stop as soon as the eval suites pass; each step costs more to build and to keep current.
2. Good: data that must stay in-country or in your control (Brightly Bank's card-data turns), or steady very high volume. Weak: "no lock-in" alone.
3. The account is the strongest wall: a dev mistake cannot reach prod, limits and keys are separate, each bill is separate.
4. Nothing by itself: a budget only alerts. Scale-to-zero, GPU limits and the teardown stop spending.
5. A region can list a GPU type and still have none for you; requests can take days.
6. What Terraform built and its ids. Lost state on a laptop, two people changing it at once (locking), and state with secrets committed to Git.
7. Any GitHub repository's job could assume the role. The trust must match the `sub` claim (repository and environment).
8. Pull requests, including from forks, must not be able to change the account; only reviewed jobs in the protected environment can apply.
9. Deleting or replacing protected resources (keys, buckets, clusters), `0.0.0.0/0` anywhere, public network access on, deletion protection off, force-destroy on, missing tags.
10. So they cannot be reached from the internet even with a wrong firewall rule. Outbound goes through NAT; cloud services through private endpoints or private access.
11. So only pods that tolerate it (vLLM) run there. Without it, ordinary pods fill an expensive GPU node.
12. Karpenter removes empty nodes (AWS); the AKS and GKE GPU pools have a minimum of 0 and the autoscaler removes empty nodes.
13. The CRD must exist before the policy object. Audit shows what would be blocked without blocking a typo-ed rollout.
14. Defence in depth: anything that reaches the pod another way (a misrouted service, a compromised pod) must still be refused.
15. Authorization in code: the owner is the token's `sub`, never a number from the conversation; `authorize` returns `deny:not-owner`.
16. A second factor cannot make an over-limit transfer acceptable, so asking for it would mislead the customer.
17. The platform gives a pod a short-lived identity it can exchange for cloud credentials; it replaces stored keys. EKS Pod Identity, Entra Workload ID, Workload Identity Federation for GKE.
18. NetworkPolicy: which pods may connect at all. AuthorizationPolicy: which proven mTLS identity may call. Both must allow it.
19. Meshed traffic travels in the HBONE mTLS tunnel on 15008, so NetworkPolicy sees that port, not the app port.
20. Traffic shows what happens, not what should happen. A person must review a learned policy before it is enforced.
21. The digest pins the exact weights; the image is scanned and signed like code; the pod needs no internet; Kyverno can verify it.
22. Bedrock Guardrails (`action` = `GUARDRAIL_INTERVENED`), Content Safety Prompt Shields (`attackDetected` true), Model Armor (`filterMatchState` = `MATCH_FOUND`).
23. Instructions hidden in third-party content (an email, a web page, a tool result). Pass that content in `documents`, not in `userPrompt`.
24. It blocks (fail closed) and answers politely. Failing open is a business decision for a specific check, written in the threat model.
25. Base weights and revision, adapter, dataset, prompt, serving config, guardrail version. Changing any one changes behaviour, so they are tested and rolled back together.
26. Leakage: the model would be graded on answers it memorised, so the score would overstate quality.
27. The Wilson lower bound for 20/20 is about 84%. Add cases until the bound reaches the level you need.
28. After its scores agree with people's on a few dozen answers (about 80 to 90% or more), and again whenever the judge model changes.
29. Every turn sends thousands of input tokens and the cluster scales but quota does not; at about 107 million input tokens a minute against a default of 2 million on Bedrock. Levers: prompt caching, routing simple turns to a small model, a quota increase asked for weeks ahead.
30. GPU use is high long before users wait; the queue is what they feel. A long cold start forces more warm replicas (or a faster start: weights in the image, pre-pulled), trading money for latency.
31. Managed: someone else runs it and you call it. Cloud-native: open-source parts you run on managed Kubernetes. The same words mean opposite designs, so a review can approve the wrong one.
32. Residency the managed service cannot meet; your own weights at steady volume with a GPU team; cost between options that pass the same evals; a regulator's portability rule; control the service lacks. "No lock-in" alone is not enough: two stacks double the work.
33. Where a request is processed depends on the deployment type or endpoint (Bedrock inference profile, Foundry deployment type, Gemini platform endpoint). A global one can process the request outside the country.
34. The open-weight model fails the full golden suite (ADR-001, option B): a cheaper wrong answer is not an option. It changes if a cheaper option passes the same golden, safety and PII suites, or a provider processes Claude in-country.
35. Prompt caching, routing simple turns to a small model, batch for work nobody waits for, shorter prompts and answers (better retrieval); then provisioned capacity for a steady base load.
36. Its weights are not released, so a self-hosted model is a different model. The exit plan is an open interface (an OpenAI-compatible API through one gateway) and an eval gate ready to test the replacement.
