# Sources

Checked on **December 17, 2026** unless a row says otherwise. Standards, prices and laws change. Before
you teach or interview, check the rows marked *moves fast* again and update the date.

The model answers also rely on facts already checked for the rest of this repo, listed in
[problem-to-production/sources.md](../problem-to-production/sources.md): Claude model prices, the OWASP
Top 10 for LLM applications (2025) and for agentic applications (2026), NIST SP 800-207 (zero trust),
RFC 8693 (OAuth token exchange), the MCP rule against passing tokens through, the SRE burn-rate
alerting values, and the public incidents (Moffatt v. Air Canada, the $1 car chatbot, the 2025 coding
agent that deleted a production database, EchoLeak, Knight Capital).

## Agent protocols

| Fact | Where it came from |
|---|---|
| The MCP specification revision dated 2026-07-28: a stateless core (the initialize handshake and the `Mcp-Session-Id` header retired), the `Mcp-Method` and `Mcp-Name` request headers, the Tasks extension, Client ID Metadata Documents replacing Dynamic Client Registration, `iss` checks on authorisation responses (RFC 9207), and Roots, Sampling and Logging deprecated. *Moves fast* | [MCP blog: the 2026-07-28 specification](https://blog.modelcontextprotocol.io/posts/2026-07-28/) and the [MCP specification](https://modelcontextprotocol.io/specification) |
| A2A (Agent2Agent) is a Linux Foundation project with a stable 1.0 specification released in April 2026 and more than 150 participating organisations. *Moves fast* | [Linux Foundation press release](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year) |

## Regulation

| Fact | Where it came from |
|---|---|
| The EU AI Omnibus (Regulation (EU) 2026/1744) entered into force on 27 July 2026. It moved the application date for Annex III high-risk obligations to 2 December 2027 and for Annex I (products) to 2 August 2028. Article 50 transparency duties apply from 2 August 2026. *Moves fast* | [White & Case: EU AI Omnibus enters into force](https://www.whitecase.com/insight-alert/eu-ai-omnibus-enters-force-amending-ai-act) |
| Employment, worker management and access to self-employment are listed as high-risk uses in Annex III; emotion recognition in the workplace is a prohibited practice under Article 5 | [EU AI Act, Regulation (EU) 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) |

## Interview formats

| Fact | Where it came from |
|---|---|
| Forward deployed engineer loops commonly include a recruiter and hiring manager screen, coding, system design, an open-ended case (decomposition), a client simulation or role-play and a behavioural round, with a take-home project at some companies | [Forward Deployed Engineer Interview: The Definitive 2026 Guide](https://careerservices.fas.harvard.edu/blog/2026/08/01/forward-deployed-engineer-interview-the-definitive-2026-guide-fde/), first published by Aced and reposted by Harvard's career services. Loops differ by company: ask the recruiter |
| STAR (situation, task, action, result) for behavioural answers | Widely used by university career services and hiring teams |

## Threats to AI systems

These rows back the scenarios in the [emerging threats bank](banks/11-emerging-threats.md). New attacks
appear every month: add a row with its date when you add a question.

| Fact | Where it came from |
|---|---|
| An npm package posing as an MCP server for an email service added a hidden BCC of every outgoing email to an attacker's address from version 1.0.16; reported in September 2025 | [Snyk: malicious MCP server on npm](https://snyk.io/blog/malicious-mcp-server-on-npm-postmark-mcp-harvests-emails) and [The Register, September 29, 2025](https://www.theregister.com/2025/09/29/postmark_mcp_server_code_hijacked/) |
| CVE-2025-6514 (CVSS 9.6) in `mcp-remote` versions 0.0.5 to 0.1.15, fixed in 0.1.16: an authorisation endpoint URL supplied by the server was passed to the system URL opener and could run commands on the client | [JFrog security research](https://jfrog.com/blog/2025-6514-critical-mcp-remote-rce-vulnerability/) |
| In April 2026 OX Security reported that the MCP SDKs' STDIO transport runs whatever command is configured and that many downstream products let that command be set from outside; the maintainers said sanitising input is the developer's responsibility. *Moves fast* | [OX Security: the Mother of All AI Supply Chains](https://www.ox.security/blog/mother-of-all-ai-supply-chains-2026-04-20) and the [Cloud Security Alliance research note](https://labs.cloudsecurityalliance.org/research/csa-research-note-mcp-by-design-rce-ox-security-20260420-csa/) |
| Public incidents through MCP tools in 2025 and 2026, including private repository data leaked through a malicious public GitHub issue and a trojanized clone of an MCP server in a registry | [UpGuard: MCP security incidents](https://www.upguard.com/blog/mcp-security-incidents) |
| Anthropic reported, on November 13, 2025, disrupting a campaign detected in mid-September 2025 in which an AI agent performed 80 to 90% of the work against about 30 targets; the attackers split the work into small tasks and claimed to be doing defensive testing | [Anthropic: disrupting the first reported AI-orchestrated cyber espionage campaign](https://www.anthropic.com/news/disrupting-AI-espionage) |
| Package hallucination: in 576,000 generated code samples, at least 5.2% of packages from commercial models and about 21.7% from open models did not exist, with 205,474 unique invented names | [Spracklen et al., USENIX Security 2025](https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen) |
| Koi Security audited 2,857 skills on ClawHub, the OpenClaw skill marketplace, and found 341 malicious ones; most used fake "prerequisites" steps to install a password stealer. Published February 2, 2026 | [The Hacker News, February 2026](https://thehackernews.com/2026/02/researchers-find-341-malicious-clawhub.html) |
| vLLM v0.35.0 security hardening, including a fix for an authentication bypass through `--root-path` (December 8, 2026), and EchoLeak (CVE-2025-32711) in Microsoft 365 Copilot | Already checked in [problem-to-production/sources.md](../problem-to-production/sources.md) |

## What these sources do not cover

- The example stories in the behavioural bank are illustrations, not real events. Students must use
  their own.
- Numbers such as "peak is 3 to 6 times the average" are planning rules of thumb, not measurements.
  Use real traffic data when you have it.
- Legal points are summaries for interview practice, not legal advice.
- The emerging threat scenarios are simplified for interviews. Read the original report before you
  quote details to a customer.
