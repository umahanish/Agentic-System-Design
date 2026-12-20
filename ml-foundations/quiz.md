# Quiz

Thirty questions: three per lesson and three on lab 10. Answers are folded under each question.

### 1. Cosine similarity

**1.** Compute cos θ for a = (1, 2) and b = (2, 4). What does the result say?
<details><summary>Answer</summary>a · b = 10, ‖a‖ ‖b‖ = √5 × √20 = 10, so cos θ = 1.0. Same direction: the same meaning, whatever the length.</details>

**2.** Why do text systems compare embeddings by cosine and not by straight-line distance?
<details><summary>Answer</summary>Direction carries meaning; length mostly reflects how much text there was. Straight-line distance mixes the two, so a short and a long text on the same topic can look far apart.</details>

**3.** A semantic cache hit threshold is lowered from 0.9 to 0.6. What risk goes up, and what is saved?
<details><summary>Answer</summary>More wrong cache hits: a different question gets a cached answer with no model call to catch it. It saves model calls, cost and latency.</details>

### 2. Nearest neighbours

**4.** With k = 3, the nearest neighbours are billing, access, access. What is the vote, and what if k = 1?
<details><summary>Answer</summary>k = 3: access (2 to 1). k = 1: billing, the single nearest.</details>

**5.** Your support team creates a new "security" queue. What must you do before a k-NN router can send tickets there?
<details><summary>Answer</summary>Add labelled security examples. k-NN can only vote for labels it has seen; it never invents a class.</details>

**6.** Name one reason a vector database uses an approximate index such as HNSW.
<details><summary>Answer</summary>Exact nearest-neighbour search compares the query with every stored vector, which is too slow for millions of vectors. An approximate index finds almost the same neighbours in milliseconds.</details>

### 3. PCA projection

**7.** In z = vᵀ(x − μ), why must v have length 1?
<details><summary>Answer</summary>So z is the position along the direction, in the data's own units. A longer v would stretch every z.</details>

**8.** PC1 and PC2 keep 66% of the variance of your embeddings. What does that mean for a 2-D plot of them?
<details><summary>Answer</summary>The plot shows two thirds of how the points differ. A third is hidden, so points that look close may be far apart in the dimensions you dropped.</details>

**9.** How can PCA help you run an agent in production?
<details><summary>Answer</summary>Plot this week's questions against last month's components to see drift, new clusters with no knowledge-base article, and outliers worth reviewing or adding to evals.</details>

### 4. Bayes' rule

**10.** A detector catches 99% of attacks with a 1% false positive rate. Attacks are 1 in 1,000. Roughly what share of alarms are real?
<details><summary>Answer</summary>In 100,000 items: 99 attacks caught, about 999 false alarms. 99 / 1,098 ≈ 9%.</details>

**11.** Which matters more when the event is rare: higher recall or a lower false positive rate?
<details><summary>Answer</summary>A lower false positive rate. With a small prior, the false alarms from the huge clean group swamp the true alarms.</details>

**12.** Why can't you multiply the evidence from two prompts to the same model as if they were independent?
<details><summary>Answer</summary>Their errors are correlated: what fools one probably fools the other. Bayes' rule stacks independent evidence only.</details>

### 5. Logistic regression

**13.** w = 2, b = −4. At which x is p = 0.5?
<details><summary>Answer</summary>Where z = 0: 2x − 4 = 0, so x = 2.</details>

**14.** Define precision and recall for an escalation model.
<details><summary>Answer</summary>Precision: of the tickets sent to a person, the share that needed one. Recall: of the tickets that needed a person, the share that got one.</details>

**15.** Why log the probability p and not only the decision?
<details><summary>Answer</summary>So you can replay a different threshold over past traffic, check calibration and explain any single decision later.</details>

### 6. Entropy

**16.** What is the entropy of [0.5, 0.5] and of [1, 0], in bits?
<details><summary>Answer</summary>1 bit and 0 bits.</details>

**17.** A router outputs [0.45, 0.45, 0.05, 0.05]. Its entropy is about 1.47 bits. With a 1-bit limit, what does the agent do?
<details><summary>Answer</summary>Ask a person, or ask the user a clarifying question: it cannot choose between the top two teams.</details>

**18.** The model gives the right next token p = 0.5. What is the cross-entropy in bits, and what happens to it during training?
<details><summary>Answer</summary>−log₂ 0.5 = 1 bit. Training lowers the average of this number over many tokens by gradient descent.</details>

### 7. Linear regression

**19.** Write the MSE of a line in words.
<details><summary>Answer</summary>The average of the squared differences between the predictions and the real values.</details>

**20.** Latency = 0.012 s × tokens + 0.4 s. How many output tokens fit in a 10 s timeout?
<details><summary>Answer</summary>(10 − 0.4) / 0.012 = 800 tokens, before any safety margin.</details>

**21.** Why is predicting far outside the data range risky?
<details><summary>Answer</summary>The line is only checked where there is data. Outside it, the real relationship may bend (for example, latency rises sharply near a server's capacity).</details>

### 8. Partial derivatives

**22.** What does ∂J/∂w = −3 tell you?
<details><summary>Answer</summary>If w grows a little (holding the other parameters still), the loss falls at about 3 units per unit of w. Increase w.</details>

**23.** How do you check a derivative you worked out by hand?
<details><summary>Answer</summary>A central difference: (J(w + h) − J(w − h)) / 2h with a small h. It should match the formula.</details>

**24.** What does autograd in PyTorch or JAX compute for you?
<details><summary>Answer</summary>The partial derivative of the loss with respect to every parameter (the gradient), by the chain rule (backpropagation).</details>

### 9. Gradient descent

**25.** Write the gradient descent update for w.
<details><summary>Answer</summary>w ← w − η ∂J/∂w.</details>

**26.** The loss goes 10, 4, 12, 90. What happened, and what do you change?
<details><summary>Answer</summary>The learning rate is too high: the steps overshoot the minimum and climb. Lower it.</details>

**27.** Name two ways LLM training differs from lab 9.
<details><summary>Answer</summary>Any two of: billions of parameters; cross-entropy loss on text; small random batches (stochastic); the Adam optimiser; a learning-rate schedule; many GPUs in parallel.</details>

### Lab 10: the ticket router

**28.** In what order does the router check its rules, and why does that order matter?
<details><summary>Answer</summary>p(person) first, then entropy, then the article score, then the top vote. A customer who needs a person, or a router that is unsure, must not get an automatic answer however good the article looks.</details>

**29.** The phishing ticket goes to the access team. What is the cause, and the fix?
<details><summary>Answer</summary>No security examples exist, so k-NN can only vote for the teams it knows. Add a security intent with labelled examples (and an article), then re-run the evals.</details>

**30.** Name the four numbers you would log for every routed ticket.
<details><summary>Answer</summary>The vote probabilities (or the top probability), the entropy, p(needs a person) and the best article's cosine score, plus the action taken.</details>
