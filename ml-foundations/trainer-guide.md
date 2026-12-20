# Trainer guide

For a trainer teaching IT professionals who build or review agentic AI systems. No API keys, no installs: every lab runs on any laptop with Python 3.10 or newer in under a second, so the whole room can follow along on their own machines.

## Before the session

1. Run the pre-flight from the repository root: `python3 ml-foundations/run_all_checks.py`. Every line should say `PASS` (the Mermaid check may say `SKIP`).
2. Ask learners to run `python3 ml-foundations/labs/lab01_cosine_similarity.py` before the day. Anyone without Python can pair, or use a browser-based Python such as a GitHub Codespace.
3. Open the [visual guide](visual-guide.md) in a browser. The pictures animate on GitHub and in any browser; put the [poster](assets/ml-maths-poster.svg) on screen as people arrive.
4. Learners need no calculus. Lessons 8 and 9 build the one rule they need (the slope of a square) on the board.

## Timing (one day, about 7 hours)

| Time | Block | Material | Notes |
|---|---|---|---|
| 0:00 | Opening | The poster and the [agent map](assets/ml-in-an-agent.svg) | "Every box in your agent hides one of these nine formulas." Ask which ones they have already used without knowing |
| 0:15 | Lesson 1 and lab 1 | Cosine similarity | Do (3, 4) · (4, 3) on the board first. Then the hotel-refund cache miss |
| 1:00 | Lesson 2 and lab 2 | Nearest neighbours | Have pairs argue k = 1 vs k = 5 before running step 3 |
| 1:40 | Break | | |
| 1:50 | Lesson 3 and lab 3 | PCA | Draw a cloud and a line on the board; "squash onto the line" |
| 2:30 | Lesson 4 and lab 4 | Bayes' rule | The strongest moment of the day: ask the room to guess P(attack \| flag) before revealing 19% |
| 3:10 | Lunch | | |
| 4:00 | Lesson 5 and lab 5 | Logistic regression | Let tables pick a threshold for a bank, a retailer and a hospital, then compare |
| 4:40 | Lesson 6 and lab 6 | Entropy | Link back: lab 5's 80% "yes" still has 0.72 bits of doubt |
| 5:15 | Break | | |
| 5:25 | Lessons 7 to 9, labs 7 to 9 | Regression, partial derivatives, gradient descent | Teach as one story: score a line, find the slope, walk downhill. Run lab 9 with `--lr 0.9` live |
| 6:25 | Lab 10 | The ticket router | Pairs tune the policy for two businesses and present one decision they would log |
| 6:50 | Quiz and close | [quiz.md](quiz.md) | Questions 2, 10, 14, 17, 26 and 28 make a good 10-minute round |

**Three sessions of 2.5 hours:** lessons 1 to 3 with labs; lessons 4 to 6 with labs; lessons 7 to 9 and lab 10. **A 90-minute taster:** lessons 1, 4 and 6 with their labs, then the lab 10 demo.

## Teaching moments

- **Cosine 1.0 for (1, 1) and (10, 10).** Ask: "These are 12.7 apart. Same meaning?" Then show that a short and a long ticket about refunds are the same direction.
- **The floor in retrieval.** Rank 3 for the refund question scores 0.06. Ask what it costs to put it in the prompt every time, at a million requests a day.
- **"Still late" votes billing with Euclidean distance.** A short vector is near other short vectors, whatever their topic. That is why vector databases default to cosine or dot product.
- **19% real alarms.** Most engineers guess 90% or more. Count people, not percentages, and the room gets it.
- **The threshold table in lab 5** is a business conversation, not a maths one. Ask who in their organisation should own it.
- **Entropy beats top-probability.** Three tickets have "billing" on top; only entropy shows the router is guessing.
- **The first step of gradient descent jumps b to 5.4.** The loss is steepest along b, which is also why η = 0.9 diverges. One picture, two lessons.
- **The phishing ticket in lab 10** goes to the access team. k-NN never invents a class. Ask: "What would catch this in production?" (A far-from-all-examples alarm, and a security intent with examples.)

## Likely questions

| Question | Short answer |
|---|---|
| Why no numpy? | So every line of maths is visible and the labs run on locked-down corporate laptops with no installs. Each lesson shows the numpy or scikit-learn call to use at work |
| Are the nine named dimensions real? | No. Real embeddings learn hundreds or thousands of unnamed dimensions. The maths is identical; naming them makes it explainable |
| Does Claude use these? | Every LLM is trained with cross-entropy and a gradient descent optimiser, and agents built on any model use cosine retrieval, thresholds and classifiers around it. The lessons describe the general methods, not any vendor's internal details |
| Should we build k-NN or train a classifier? | k-NN is quick to start and easy to update. Train a classifier when you have enough labelled data, need speed at scale, or want calibrated probabilities |
| Isn't a 1-bit entropy limit arbitrary? | Yes, like every threshold. Start there, log the entropy of every decision, and tune it against the cost of wrong routes and hand-overs |

## Five-minute live demo

```bash
cd ml-foundations/labs
python3 lab04_bayes.py | head -20          # guess first, then reveal 19%
python3 lab09_gradient_descent.py --lr 0.9 --steps 10   # watch it diverge
python3 lab10_ticket_router.py             # every decision has a number
```

## Assessment

- **Formative:** `python3 check.py all` in labs/ (each learner's exercises), and the checkpoint questions in pairs.
- **Summative:** the 30-question [quiz](quiz.md); a pass is 24 or more.
- **Applied:** in lab 10, each pair writes a one-paragraph routing policy for a business of their choice, with thresholds and the numbers they would log, and defends it.
