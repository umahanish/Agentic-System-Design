# Visual guide

Every picture in this module, with a text equivalent below it. The animations are optional: the text carries the same information (see [Accessibility](../ACCESSIBILITY.md)). The pictures are computed from the lab code and data, so regenerate them with `python3 ml-foundations/tools/gen_visuals.py` from the repository root after you change a dataset.

## The poster: nine ideas on one page

![The maths behind machine learning, and where agents use it](assets/ml-maths-poster.svg)

Nine tiles, one per lesson, each with its formula, a small animated chart and the one place an agent uses it. Print it or use it as the opening slide.

## Where the ideas sit in one agent request

![Where the nine ideas sit in one agent request](assets/ml-in-an-agent.svg)

Embed the question (lesson 1) → retrieve articles by cosine (1) → route by a k-NN vote (2) → check the router is sure with entropy (6) → check whether the customer needs a person with logistic regression (5) → weigh guardrail alarms with Bayes' rule (4) → budget time and tokens with regression (7) → monitor drift with PCA (3) → train the models with partial derivatives and gradient descent (8, 9) → answer or hand over (lab 10).

## 1. Cosine similarity

![Cosine similarity](assets/01-cosine-similarity.svg)

Two arrows from the origin, a question and a document, with the angle between them: θ = 48.1°, cos θ = 0.67. A shorter arrow along the question scores 1.00, because only direction counts. Beside it, retrieval for "I want my money back for a double charge": the refund article scores 0.99, the subscription article 0.58, and the rest fall below a 0.3 floor.

## 2. Nearest neighbours

![Nearest neighbours](assets/02-nearest-neighbours.svg)

Five billing points and five access points. Lines grow from the new ticket to its three nearest neighbours (0.85 access, 1.44 billing, 1.72 access), a circle marks the third, and the vote reads access 2, billing 1. Beside it, a real ticket's three nearest labelled tickets are all billing.

## 3. PCA projection

![PCA projection](assets/03-pca-projection.svg)

Twelve tickets plotted by words and minutes. The PC1 line is drawn through the mean, dashed lines drop from each point to the line, and the points slide onto it: two numbers become one, keeping 97.0% of the variance. Beside it, the ticket embeddings keep 36%, 66%, 90% and 94% with one to four components.

## 4. Bayes' rule

![Bayes' rule](assets/04-bayes-rule.svg)

A tree of 10,000 tool results: 50 attacks (47.5 flagged, 2.5 missed) and 9,950 clean (199 flagged, 9,751 pass). The bar of all 246 flagged results is 19% real and 81% false alarms. Beside it, the formula and the spam example: the word "invoice" lifts spam from 10% to 40%.

## 5. Logistic regression

![Logistic regression](assets/05-logistic-regression.svg)

Past tickets at p = 0 (agent kept them) and p = 1 (went to a person) against earlier contacts. The fitted sigmoid z = 1.10x − 2.96 draws itself; the 0.5 threshold meets it at 2.7 contacts, splitting "agent keeps it" from "send to a person". Beside it, precision and recall at thresholds 0.3, 0.5, 0.7 and 0.9.

## 6. Binary entropy

![Binary entropy](assets/06-binary-entropy.svg)

The entropy curve from 0 bits at p = 0, up to 1 bit at p = 0.5 and back to 0 at p = 1, with p = 0.802 marked at 0.72 bits. Beside it, a router's entropy for five tickets against a 1-bit limit: two are routed, three go to a person.

## 7. Linear regression

![Linear regression](assets/07-linear-regression.svg)

Twelve answers by output tokens and seconds. The best line ŷ = 12.1 ms × tokens + 0.44 s draws itself and red lines show each error; MSE = 0.268 s². Beside it, the MSE of four candidate lines and how to turn the line into a max_tokens budget.

## 8. Partial derivative

![Partial derivative](assets/08-partial-derivative.svg)

The loss along w with b held at 2: a bowl. Tangent lines appear at w = 3 (slope −2.76, increase w), at the bottom (slope 0) and at w = 15 (slope +2.58, decrease w). Beside it, the two partial derivative formulas, checked against the nudge test.

## 9. Gradient descent

![Gradient descent](assets/09-gradient-descent.svg)

Ellipses of equal loss around the minimum (12.1, 0.44). A dot walks from (0, 0) with η = 0.5: a big first step up in b, then down the long valley to the minimum. Beside it, loss curves on a log scale for η = 0.01 (crawls), 0.1 (slow), 0.5 (good) and 0.9 (diverges).
