# Stage 5 cert prep: Microsoft AB-731

**Exam:** AB-731: AI Transformation Leader. **Certification:** Microsoft Certified: AI Transformation Leader.
**Checked on:** December 12, 2026, against the [official study guide](https://learn.microsoft.com/credentials/certifications/resources/study-guides/ab-731). The guide already shows the skills measured **as of January 11, 2027**; its change log says the changes from the earlier outline are minor (wording of the audience profile, the Foundry Tools and Copilot objectives). Passing score: 700 or greater.

The study guide does not state the exam length or price. Check the exam page linked from the study guide before you book.

## Who it is for

Business decision-makers at any level who lead AI adoption: they evaluate opportunities, champion responsible AI, align AI investment with business goals and lead change. No code. That is exactly stage 5, which is why the roadmap calls it the advanced step.

For your IT-professional students: this is the exam to take when they move from building AI to deciding where the organization invests in it.

## Skills measured, mapped to this course

The topics column summarizes the study guide in our own words.

| Domain (weight) | Topics | Where this course teaches it |
|---|---|---|
| Identify the business value of generative AI solutions (35 to 40%) | Foundational concepts; cost drivers such as tokens and how they relate to ROI; fabrications, reliability and bias; prompt engineering; grounding and retrieval-augmented generation (RAG); how data affects results; secure AI; the machine learning lifecycle | This stage sections 5 to 8 (value, cost, tokens, ROI); [stage 1](../01-context-engineering/README.md) (prompting, grounding, RAG); [stage 4](../04-responsible-ai-evaluation/README.md) (fabrication, bias, secure AI) |
| Identify benefits, capabilities and opportunities for Microsoft's AI apps and services (35 to 40%) | Microsoft Copilot versions; Copilot Chat; Copilot in Microsoft 365 apps; Copilot Studio; Microsoft Graph; the Researcher and Analyst agents; build, buy or extend, and the Copilot extensibility options; Foundry Tools, Azure Vision in Foundry Tools, Azure AI Search, Microsoft Foundry; matching a model or service to a business need | [Stage 3](../03-agent-development/README.md) (Copilot Studio); stage 1 (retrieval, the role Azure AI Search plays); this stage section 2 (matching the pattern to the step). The product catalogue is self-study |
| Identify an implementation and adoption strategy (20 to 25%) | Responsible AI principles (fairness, reliability and safety, privacy and security, inclusiveness, transparency, accountability); governance and an AI council; the adoption team, barriers to adoption and a champions program; the data, security, privacy and cost impact of a rollout; Copilot licensing options (paid subscriptions, pay-as-you-go agents, chat included with eligible Microsoft 365 plans); Foundry pricing (pay-as-you-go and commitment tiers) | This stage sections 9 and 10 (adoption, governance); stage 4 (responsible AI controls and evidence) |

## How the course concepts translate to the exam

| In this course | Exam vocabulary |
|---|---|
| Tokens times price in `roi.py` | Cost drivers, tokens, ROI |
| Use-case scoring table | Identifying opportunities, matching a solution to a need |
| Plain automation versus grounded assistant versus agent | Build, buy or extend; choosing between Copilot, Copilot Studio and Foundry |
| Stage 1 grounding and citations | Grounding, RAG, reducing fabrications |
| Stage 4 scorecard and release gate | Reliability, responsible AI, accountability |
| Sponsor, champions, feedback loop | Adoption team, champions program, overcoming barriers |
| Named owner and review board | Governance, AI council |

## Study plan (three weeks, about 10 hours)

1. Read the study guide and its change log once. Mark every product you could not explain to a manager in one sentence.
2. Do the Microsoft Learn training linked from the exam page.
3. Build a one-page "which tool when" sheet: Copilot Chat, Copilot in the Microsoft 365 apps, Copilot Studio agents, Microsoft Foundry, Azure AI Search. For each: who uses it, what problem it solves, how it is paid for.
4. Write the business case from this stage's lab for a real process at your organization. Most of domain 3 is practice for that conversation.
5. Use the self-check below.

## Self-check

- [ ] I can explain why tokens matter to cost, and estimate a monthly AI usage cost from volume, tokens and price.
- [ ] I can explain fabrication, why grounding reduces it, and what grounding cannot fix.
- [ ] I can say when to buy (use Copilot as is), extend (add agents or connectors) or build (Foundry), with an example of each.
- [ ] I can describe what Microsoft Graph gives Copilot, and why permissions matter for it.
- [ ] I can name the six Microsoft responsible AI principles and one control for each.
- [ ] I can explain what an AI council does and who should sit on it.
- [ ] I can design a champions program and name three common barriers to adoption.
- [ ] I can explain the difference between per-user subscriptions and pay-as-you-go agents in business terms.

## Practice questions (written for this course, not from the exam)

1. A department wants an assistant that answers from its own SharePoint policies, inside Microsoft 365, with little development. What is the best first option?
   a) Train a custom model in Foundry b) A Copilot Studio agent with the SharePoint site as knowledge c) A spreadsheet macro d) Buy a new ticketing system
2. A pilot saves 700 hours a month, but finance says the budget did not change. What is the most likely explanation?
   a) The model was too expensive b) Saved time was capacity that was not redirected to paid work c) The tokens were miscounted d) The pilot used the wrong model
3. Which role helps most with adoption inside each team?
   a) The AI council b) The vendor c) Champions d) The finance partner
4. Leadership worries that the assistant may invent policy that does not exist. Which approach addresses this most directly?
   a) Grounding answers in approved documents with citations b) More training sessions c) A larger context window d) Pay-as-you-go licensing
5. Which input usually has the smallest effect on the ROI of a service desk assistant?
   a) Ticket volume b) Minutes per ticket c) Model price per token d) Hourly cost of staff

**Answers:** 1 b, 2 b, 3 c, 4 a, 5 c.
