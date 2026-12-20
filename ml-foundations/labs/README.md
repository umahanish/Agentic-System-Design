# Machine learning foundations labs

Ten labs: one per lesson, and lab 10, which puts lessons 1, 2, 5 and 6 together in a ticket router for an agent. Each runs on a laptop in well under a second, with **no GPU, no API key, no network and no installs** beyond Python 3.10 or newer. The maths is written out in plain Python in [`mlmath/`](mlmath/), so you can read every line; each lesson shows the numpy or scikit-learn one-liner you would use at work.

```bash
cd ml-foundations/labs
python3 lab01_cosine_similarity.py     # run a lab's demo
python3 check.py lab01                 # check your exercise answers
python3 check.py all --solution        # check every reference answer
python3 -m unittest discover -s tests  # the module's own tests
python3 ../run_all_checks.py           # pre-flight before teaching
```

On Windows, use `py` or `python` in place of `python3`.

## How every lab works

1. **Run the demo** and compare your output with the *Expected output* below. The data is fixed, so the numbers are the same on every laptop.
2. **Answer the checkpoint questions** in your own words, in pairs.
3. **Try the variations.** Every lab takes flags; add `--help` to see them.
4. **Do the exercise.** Open `exercises/labNN.py`, replace each `raise NotImplementedError` with your code, and run `python3 check.py labNN`. Every failure prints a `Fix:` line that says what to change. Reference answers are in `solutions/`.

| Folder or file | What is in it |
|---|---|
| `labNN_*.py` | The ten lab demos |
| `mlmath/` | The maths engine: vectors, the toy embedding, k-NN, PCA, Bayes, logistic regression, entropy, regression and gradient descent |
| `mlmath/data.py` | The small, made-up datasets every lab uses |
| `exercises/` | Your exercise files, with signatures, docstrings and TODOs |
| `solutions/` | Reference answers (try first, then compare) |
| `check.py` | Checks an exercise and names the fix |
| `tests/` | Unit tests for the engine, the labs and the checker |

> **About the toy embedding.** Real embedding models learn 1,024 or more dimensions that nobody can name. Lab 1 uses nine **named** dimensions (billing, refund, access, hardware, shipping, security, travel, urgency, politeness) and a small word table, so you can see *why* two texts are close. Cosine, k-NN and PCA work exactly the same on real embeddings.

---

## Lab 1: Cosine similarity

Lesson: [Cosine similarity](../lessons/01-cosine-similarity.md). Time: 25 minutes.

**Step 1.** Run `python3 lab01_cosine_similarity.py` and read the first table.

```text
a        b          a.b  |a||b|  cos     angle_deg  euclidean
a=(3,4)  b=(4,3)     24  25.000   0.960     16.260      1.414
a=(1,1)  b=(10,10)   20  20.000   1.000      0.000     12.728
a=(1,0)  b=(0,2)      0   2.000   0.000     90.000      2.236
a=(2,1)  b=(-2,-1)   -5   5.000  -1.000    180.000      4.472
```

✅ **Checkpoint 1.** Which pair is farthest apart by Euclidean distance, and why does it still score 1.0?

**Step 2.** The query is embedded into the named dimensions: `refund 1.7, billing 1.2`.

**Step 3.** Retrieval ranks the eight knowledge-base articles.

```text
rank  id    article                          cosine
   1  KB01  Refunds for duplicate charges     0.994
   2  KB07  Change your subscription          0.577
   3  KB03  Unlock a locked account           0.063
Top 3 with a floor of 0.3: the agent puts KB01, KB07 into its prompt.
```

✅ **Checkpoint 2.** What would the agent's prompt contain without the 0.3 floor, and what would that cost?

**Step 4.** The semantic cache: the paraphrase scores 0.995 (hit), the hotel refund 0.524 (miss).

✅ **Checkpoint 3.** Lower the threshold until the hotel question hits. Is that answer right for the user?

**Variations.** `--query "my parcel never came" --top 2`, `--cache-threshold 0.5 --min-score 0`.

**Exercise.** In `exercises/lab01.py` write `dot()`, `norm()`, `cosine()` and `top_k()`. Then `python3 check.py lab01`.

---

## Lab 2: Nearest neighbours

Lesson: [Nearest neighbours](../lessons/02-nearest-neighbours.md). Time: 25 minutes.

**Step 1.** Run `python3 lab02_nearest_neighbours.py`. On the flat map the 3 nearest points vote `access` (0.85, 1.44, 1.72).

**Step 2.** A new ticket is routed by its 3 nearest labelled tickets.

```text
Ticket: 'I was charged twice and want a refund for the delivery' -> refund 1.8, billing 1.2, shipping 1.0
rank  example                                      intent   distance
   1  Order cancelled but no refund yet            billing     0.000
   2  I want my money back                         billing     0.108
   3  Please refund the double payment on my card  billing     0.207
Vote: 'billing'.
```

✅ **Checkpoint 1.** The ticket mentions a delivery too. Why does it still go to billing?

**Step 3.** Leave-one-out accuracy hides each example in turn and predicts it from the rest.

```text
k  cosine  euclidean
1   1.000      0.964
3   0.964      0.964
5   0.929      0.964
7   0.929      1.000
Misses with k = 3 and cosine: 'Account locked after my card payment failed' (labelled access, voted billing)
```

✅ **Checkpoint 2.** The miss mentions both a locked account and a card payment. What would you add to fix it: a bigger k, or more examples?

**Step 4.** One short ticket, two distances: "Still late" goes to **shipping** with cosine and to **billing** with Euclidean distance.

**Variations.** `--ticket "my delivery was charged twice" --k 5`, `--distance euclidean`.

**Exercise.** Write `euclidean()`, `majority_vote()` (a tie goes to the nearest) and `knn_predict()`. Then `python3 check.py lab02`.

---

## Lab 3: PCA

Lesson: [PCA projection](../lessons/03-pca-projection.md). Time: 25 minutes.

**Step 1.** Run `python3 lab03_pca.py`.

```text
Mean (words, minutes) = (43.8, 20.6)
PC1 direction v = (0.915, 0.404), |v| = 1
Variance along PC1 507.1 of 523.0 total: 97.0% retained with one number per ticket.
```

✅ **Checkpoint 1.** Work out z for the ticket with 12 words and 9 minutes by hand. Do you get about −33.8?

**Step 2.** The 24 nine-dimensional ticket embeddings: PC1 keeps 36%, PC1 and PC2 together 66%. You need 4 of the 9 components for 90%.

**Step 3.** Every ticket is plotted on PC1 and PC2 in the terminal, one mark per intent.

✅ **Checkpoint 2.** Which intents form tight clusters, and which spread out? What would a new cluster in next month's tickets mean?

**Variations.** `--components 4`.

**Exercise.** Write `center()`, `project()` and `components_needed()`. Then `python3 check.py lab03`.

---

## Lab 4: Bayes' rule

Lesson: [Bayes' rule](../lessons/04-bayes-rule.md). Time: 20 minutes.

**Step 1.** Run `python3 lab04_bayes.py`. The word "invoice" raises spam from 10% to 40%.

**Step 2.** A prompt-injection guardrail checks 10,000 tool results.

```text
  attacks flagged     47.5  #######
  clean flagged      199.0  ##############################
  attacks missed       2.5
P(attack | flagged) = 19.3%. Most alarms are false although the detector is '95% accurate'.
```

✅ **Checkpoint 1.** Explain the 19% to a product owner using only the counts, without the formula.

**Step 3.** The table sweeps the attack rate and the false positive rate. At a 0.5% attack rate, cutting false alarms from 2% to 0.2% lifts the posterior from 19% to 71%.

✅ **Checkpoint 2.** Your security lead wants to block every flagged tool result. What do you propose instead?

**Step 4.** A second, independent check that also fires lifts 19.3% to 81.1%.

**Variations.** `--prior 0.05 --fpr 0.01`, `--recall 0.99`.

**Exercise.** Write `evidence()`, `posterior()` and `alerts()`. Then `python3 check.py lab04`.

---

## Lab 5: Logistic regression

Lesson: [Logistic regression](../lessons/05-logistic-regression.md). Time: 25 minutes.

**Step 1.** Run `python3 lab05_logistic_regression.py` and read the sigmoid table: z = 0 gives 0.5, z = 1.4 gives 0.802.

**Step 2.** Training on 24 past tickets gives:

```text
z = w x + b with w = 1.104, b = -2.963. Log loss 0.383 (a coin flip is 0.693).
New ticket with 3 earlier contacts: z = 0.35, p = 58.6%.
```

✅ **Checkpoint 1.** At how many earlier contacts does p cross 0.5? (Solve wx + b = 0.)

**Step 3.** Four thresholds side by side.

```text
threshold  sent_to_person  needed_person_missed  precision  recall
    0.300              16                     1      0.688   0.917
    0.500              12                     2      0.833   0.833
    0.700               9                     4      0.889   0.667
    0.900               6                     6      1.000   0.500
```

✅ **Checkpoint 2.** A missed upset customer costs five times as much as a person reading a ticket that did not need them. Which threshold do you pick?

**Variations.** `--contacts 4 --threshold 0.7`.

**Exercise.** Write a numerically stable `sigmoid()`, `predict_proba()` and `decide()`. Then `python3 check.py lab05`.

---

## Lab 6: Entropy

Lesson: [Binary entropy and cross-entropy](../lessons/06-binary-entropy.md). Time: 25 minutes.

**Step 1.** Run `python3 lab06_entropy.py`. H(0.5) = 1 bit; H(0.802) = 0.72 bits; H(0) = H(1) = 0.

**Step 2.** A four-way router decides when to ask a person.

```text
ticket                                top      p_top  H_bits  action
Refund the double charge              billing  0.940   0.423  route to billing
Password reset link fails             access   0.850   0.848  route to access
Charged for a parcel that never came  billing  0.480   1.242  ask a person
Locked out and charged twice          billing  0.400   1.722  ask a person
Thanks for the help                   billing  0.250   2.000  ask a person
```

✅ **Checkpoint 1.** Why is "the top probability is above 0.4" a worse rule than "entropy is below 1 bit"?

**Step 3.** Cross-entropy for four possible next tokens: the likely "refund" costs 0.51 bits, the unlikely "cat" 4.84 bits.

**Step 4.** Temperature: at 0.2 the top token gets 0.999 and the entropy is near 0; at 2.0 it gets 0.48.

✅ **Checkpoint 2.** Which temperature do you use for a router, and which for brainstorming names?

**Variations.** `--max-bits 0.8`, `--max-bits 1.5`.

**Exercise.** Write `entropy()`, `binary_entropy()`, `cross_entropy_bits()` and `should_ask_person()`. Then `python3 check.py lab06`.

---

## Lab 7: Linear regression

Lesson: [Linear regression](../lessons/07-linear-regression.md). Time: 25 minutes.

**Step 1.** Run `python3 lab07_linear_regression.py`. Three guessed lines score MSE 2.397, 2.482 and 0.273.

**Step 2.** The exact best line:

```text
y_hat = 0.01207 x + 0.438  ->  12.1 ms per output token, 0.44 s before the first token.
MSE J = 0.2679 s^2, so a typical miss is about sqrt(J) = 0.52 s.
```

The text plot shows the line through the twelve measured answers.

✅ **Checkpoint 1.** What do the slope and the intercept mean for a user waiting on the answer?

**Step 3.** The line in use: a 1,000-token answer takes about 12.5 s, and a 12 s timeout fits about 958 output tokens.

✅ **Checkpoint 2.** Why is the 1,000-token prediction less trustworthy than the 500-token one?

**Variations.** `--tokens 1500 --timeout 15`.

**Exercise.** Write `predict()`, `mse()` and `fit_line()`. Then `python3 check.py lab07`.

---

## Lab 8: Partial derivatives

Lesson: [Partial derivatives](../lessons/08-partial-derivative.md). Time: 20 minutes.

The lab measures x in thousands of tokens, so w is seconds per 1,000 tokens.

**Step 1.** Run `python3 lab08_partial_derivatives.py`. The slice of the loss along w (b fixed at 2) falls from 19.7 at w = 0 to 0.87 at w = 9, then rises again: a bowl.

**Step 2.** Formula and nudge test agree:

```text
partial                                formula  numeric
dJ/dw = (2/n) sum x_i (y_hat_i - y_i)   -1.421   -1.421
dJ/db = (2/n) sum (y_hat_i - y_i)       -1.855   -1.855
```

✅ **Checkpoint 1.** Both are negative. Which way do you move w and b?

**Step 3.** The signs, read aloud.

✅ **Checkpoint 2.** Run `--w 15 --b 0`. What changes, and why?

**Exercise.** Write `dj_dw()`, `dj_db()` and `numeric_derivative()`. Then `python3 check.py lab08`.

---

## Lab 9: Gradient descent

Lesson: [Gradient descent](../lessons/09-gradient-descent.md). Time: 25 minutes.

**Step 1.** Run `python3 lab09_gradient_descent.py`.

```text
step  w       b      J
   0   0.000  0.000  37.224
   1   2.866  5.388   6.261
  10   5.826  3.123   2.407
  50  11.134  0.841   0.316
 200  12.072  0.438   0.268
After 200 steps: w = 12.072, b = 0.438. Exact answer (lab 7): w = 12.073, b = 0.438.
```

✅ **Checkpoint 1.** Why does b shoot up to 5.4 on the first step and then come back down?

**Step 2.** The loss curve falls steeply, then flattens.

**Step 3.** Five learning rates: 0.01 and 0.1 are still going after 100 steps, 0.5 and 0.8 reach the bottom, 0.9 diverges.

✅ **Checkpoint 2.** Why does b need a smaller step than w here? (Hint: look at lab 8.)

**Variations.** `--lr 0.9 --steps 30`, `--lr 0.05 --steps 2000`.

**Exercise.** Write `step()`, `descend()` and `diverged()`. Then `python3 check.py lab09`.

---

## Lab 10: A ticket router for an agent

Time: 30 to 45 minutes. Uses lessons 1, 2, 5 and 6.

For each new ticket the router:

1. embeds the text (lesson 1);
2. asks its 5 nearest labelled tickets to vote, and turns the vote into probabilities (lesson 2);
3. measures its own doubt as entropy (lesson 6);
4. predicts whether the customer needs a person with logistic regression (lesson 5);
5. retrieves the closest article by cosine (lesson 1);
6. decides, in this order: a person if p(person) ≥ 0.8; a person if entropy > 1 bit; answer with the article if its cosine ≥ 0.95; otherwise route to the team with the most votes.

![Where the nine ideas sit in one agent request](../assets/ml-in-an-agent.svg)

**Step 1.** Run `python3 lab10_ticket_router.py`.

```text
ticket                                        votes            H_bits  p_person  article    action
Refund the double charge on my card please    1.0/0.0/0.0/0.0   0.000     0.049  KB01 0.93  route to billing team
My password reset link does not work          0.0/1.0/0.0/0.0   0.000     0.135  KB02 1.00  answer with article (access)
The laptop screen is cracked and I need it t  0.0/0.0/1.0/0.0   0.000     0.320  KB05 1.00  answer with article (hardware)
Package tracking has not moved for a week     0.0/0.0/0.0/1.0   0.000     0.928  KB04 1.00  person: customer needs one
Thanks for the help                           0.6/0.2/0.0/0.2   1.371     0.049  KB01 0.00  person: router unsure
Suspicious email asks for my password and ca  0.0/1.0/0.0/0.0   0.000     0.135  KB06 0.77  route to access team
I was charged for a delivery that never arri  0.0/0.0/0.0/1.0   0.000     0.586  KB04 0.92  route to shipping team
Locked out of my account and charged twice u  0.0/1.0/0.0/0.0   0.000     0.975  KB03 0.72  person: customer needs one
```

✅ **Checkpoint 1.** Which ticket is routed to the wrong team, and why can k-NN never get it right with these examples?

✅ **Checkpoint 2.** Run with `--answer-at 0.9`. Which tickets now get an automatic answer, and is each answer right for the customer?

**Step 2.** Tune the policy for two businesses and compare the summaries:

- A bank that must never auto-answer a wrong article: `--answer-at 0.98 --escalate-at 0.5`.
- A retailer that wants fewer hand-overs: `--max-bits 1.5 --escalate-at 0.95 --answer-at 0.9`.

**Step 3.** Route your own ticket: `--ticket "Courier lost my parcel and I want a refund"`.

✅ **Checkpoint 3.** For each decision the router made, name the number you would log and the chart you would watch in production.

**Exercise.** Write `route()` in `exercises/lab10.py`: the same policy as a pure function, so you can unit-test it. Then `python3 check.py lab10`.

**Take it further (optional, needs installs and an API key).** Replace `embed()` with a real embedding model, retrain the escalation model on your own labelled tickets with scikit-learn, and compare the summary. Keep the policy and the tests the same.
