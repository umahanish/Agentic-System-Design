# Stage 3 cert prep: Microsoft Applied Skills for Copilot Studio

**Checked on:** December 12, 2026.

## Which credential to take now

The roadmap says "Microsoft Applied Skills". For Copilot Studio there are two names you will meet:

| Credential | Status on Microsoft Learn | What to do |
|---|---|---|
| **APL-6006: Build an agent in Microsoft Copilot Studio** | Current. Study guide last updated November 13, 2026, with no retirement notice | **Take this one.** |
| APL-7008: Create agents in Microsoft Copilot Studio | The study guide says "This Applied Skills assessment has been retired." Microsoft's page gives no date; a Microsoft-credential news site reported June 30, 2026 | Do not book it. Some courses and books still use this name. |

Sources: [APL-6006 study guide](https://learn.microsoft.com/en-us/credentials/applied-skills/resources/study-guides/apl-6006), [APL-7008 study guide](https://learn.microsoft.com/en-us/credentials/applied-skills/resources/study-guides/apl-7008), [retirement report](https://vladtalkstech.com/microsoft-learning-and-credential-news/copilot-studio-applied-skill-apl-7008-retiring/).

Applied Skills are hands-on lab assessments: you do the tasks in a live environment instead of answering multiple-choice questions. Check the study guide for the current format and any cost before you book.

## Skills checklist

The APL-6006 task list from the study guide, mapped to this course. Tick each one after you have done it yourself in Copilot Studio.

| Task group | Skills (from the study guide) | Where you practise it |
|---|---|---|
| Create and configure an agent | Create an agent; add instructions; add suggested prompts; set the primary language; set the solution for the agent | [Demo](demo-session.md) step 1, [lab](lab.md) exercise 5 |
| Configure generative AI and knowledge | Set the content moderation level; select a model; disable web search; add knowledge sources | Demo step 2, lab exercise 5; [lesson](README.md) section 6 on moderation |
| Create and configure skills | Create or update a skill; delete a skill | Practise in your tenant with the learning path linked from the study guide |
| Create and configure an agentic workflow | Add and remove workflow steps; configure steps; configure inputs and outputs; interact with humans and agents; monitor workflows | Concepts in [stage 2](../02-workflow-automation/README.md) and lesson section 5 (approvals); practise in your tenant |
| Configure tools | Add a tool to an agent; configure its inputs and outputs; update the agent instructions to reference the tool | Demo steps 6 and 8, lab exercise 7; code: lab exercise 1 |
| Share and publish an agent | Share an agent | Demo step 10 |

The skills and agentic workflow features in Copilot Studio are newer than most training material. Use the Microsoft Learn learning path that the study guide links to, and build each one at least once before the assessment.

- [ ] I can create an agent with instructions, suggested prompts, a language and a solution.
- [ ] I can add file and website knowledge, turn off web search and explain why.
- [ ] I can set the content moderation level and select a model.
- [ ] I can create, update and delete a skill.
- [ ] I can build an agentic workflow with inputs, outputs and a step where a person approves.
- [ ] I can add a tool, map its inputs and outputs and reference it in the instructions.
- [ ] I can share the agent and say who can now use it.

## A step up: AB-620

For developers who want a full certification after the Applied Skill:

**Exam AB-620: Designing and Building Integrated AI Solutions in Copilot Studio** leads to **Microsoft Certified: AI Agent Builder Associate**. Skills measured as of December 18, 2026:

| Domain | Weight |
|---|---|
| Plan and configure agent solutions | 50 to 55% |
| Integrate and extend agents in Copilot Studio | 20 to 25% |
| Test and manage agents | 25 to 30% |

Microsoft describes the candidate as "a professional developer or advanced builder who builds, extends, and integrates custom agents for enterprise-grade solutions." Source: [AB-620 study guide](https://learn.microsoft.com/credentials/certifications/resources/study-guides/ab-620).

## Practice questions (written for this course, not from the assessment)

1. Your agent answers questions about the weather even though its knowledge is only IT policy. Which setting do you check first?
   a) Primary language b) Web search c) Suggested prompts d) Sharing
2. The agent never calls your ticket-status tool. What usually fixes it?
   a) A longer agent name b) A tool description and an instruction that say when to use the tool c) More knowledge files d) A different solution
3. Unlocking an account should need a person's approval. Where does that belong?
   a) In the suggested prompts b) In the tool or workflow as an approval step c) In the agent description d) Nowhere, the model can decide
4. Which is an Applied Skills assessment?
   a) A multiple-choice exam b) A hands-on lab where you complete tasks c) A course completion badge d) A project review by a manager

**Answers:** 1 b, 2 b, 3 b, 4 b.
