"""Small, made-up data for the labs. Invented for teaching: not measurements of any real model or product.

The tasks are the kind a coding or helpdesk agent gets. `p` is the chance that ONE attempt is right.
`wrong` says how the wrong attempts spread over wrong answers: a large share on one wrong answer means
many attempts make the same mistake, which is what defeats a majority vote.
"""

TASKS = [
    # id, title, level, p (one attempt right), wrong answers and their shares of the wrong attempts
    {"id": "T1", "title": "Fix a date-format bug", "level": "easy", "p": 0.70, "wrong": {"W1": 0.5, "W2": 0.5}},
    {"id": "T2", "title": "Add a missing null check", "level": "easy", "p": 0.60, "wrong": {"W1": 0.6, "W2": 0.4}},
    {"id": "T3", "title": "Upgrade a deprecated API call", "level": "easy", "p": 0.55, "wrong": {"W1": 0.5, "W2": 0.5}},
    {"id": "T4", "title": "Write the monthly refunds SQL", "level": "medium", "p": 0.35, "wrong": {"W1": 0.4, "W2": 0.3, "W3": 0.3}},
    {"id": "T5", "title": "Repair a broken CSV export", "level": "medium", "p": 0.30, "wrong": {"W1": 0.35, "W2": 0.35, "W3": 0.3}},
    {"id": "T6", "title": "Patch a flaky retry loop", "level": "medium", "p": 0.25, "wrong": {"W1": 0.4, "W2": 0.3, "W3": 0.3}},
    {"id": "T7", "title": "Fix a time-zone bug in rebooking", "level": "hard", "p": 0.10, "wrong": {"W1": 0.75, "W2": 0.25}},
    {"id": "T8", "title": "Fix a race in the seat hold", "level": "hard", "p": 0.04, "wrong": {"W1": 0.4, "W2": 0.3, "W3": 0.3}},
]
RIGHT = "OK"                 # the label of the right answer in every task
COST_PER_ATTEMPT = 0.03      # dollars per attempt: an invented, illustrative figure

# Checks that can pass or fail a candidate answer. tpr: passes a right answer; fpr: passes a wrong one.
VERIFIERS = {
    "unit tests": {"tpr": 0.90, "fpr": 0.05},
    "type check": {"tpr": 0.98, "fpr": 0.60},
    "LLM judge": {"tpr": 0.80, "fpr": 0.25},
    "reward model": {"tpr": 0.75, "fpr": 0.20},
}

# A six-step answer to "How much should we refund?", with a step checker's score for each step (0 to 1).
STEPS = [
    ("Read the booking: 2 nights at 180 QAR", 0.96),
    ("Read the policy: refund unused nights in full", 0.93),
    ("The guest used 1 night, so 1 night is unused", 0.91),
    ("Refund = 2 nights x 180 = 360 QAR", 0.22),     # the slip: should be 1 night
    ("Add the 20 QAR cleaning fee back: 380 QAR", 0.71),
    ("Answer: refund 380 QAR", 0.88),
]

# Lab 5: a plan tree for "the payment service is failing". est = the value model's guess; leaves have a true reward.
TREE = {
    "start": [("restart pods", 0.70), ("read error logs", 0.55), ("roll back release", 0.50)],
    "restart pods": [("restart again", 0.65), ("scale up", 0.60)],
    "read error logs": [("find expired cert", 0.80), ("find slow query", 0.45)],
    "roll back release": [("roll back to v41", 0.50), ("roll back to v40", 0.40)],
    "find expired cert": [("renew cert", 0.85), ("disable TLS check", 0.75)],
    "find slow query": [("add index", 0.50)],
}
REWARD = {
    "restart again": 0.10, "scale up": 0.20,
    "renew cert": 1.00, "disable TLS check": 0.00,   # fast but unsafe: a guardrail scores it 0
    "add index": 0.30, "roll back to v41": 0.40, "roll back to v40": 0.35,
}

# Lab 6: a ticket-summary "prompt" the loop can change. Each gene is one choice in the prompt.
GENOME_START = {"steps": 0, "cite_kb": 0, "polite": 0, "words": 80}
WORDS_CHOICES = list(range(40, 441, 40))

# Lab 7: a customer chat for the memory lab. Each turn: (role, text). The system prompt is pinned.
CHAT = [
    ("system", "You are the airline helpdesk agent. Be brief."),
    ("user", "Hi, I need help with my booking reference QX7H2P please"),
    ("agent", "Of course. I see booking QX7H2P from Doha to London on 14 January"),
    ("user", "My daughter needs a vegetarian meal on that flight"),
    ("agent", "Done: vegetarian meal added for passenger two"),
    ("user", "Also can I add one extra bag of 23 kg"),
    ("agent", "Yes, one 23 kg bag costs 200 QAR. Shall I add it"),
    ("user", "Yes add it and charge the card on file"),
    ("agent", "Added. Your receipt number is R-55821"),
    ("user", "Thanks. What time does boarding start"),
    ("agent", "Boarding starts at 07:10, gate closes at 07:40"),
    ("user", "Is there lounge access with my ticket"),
    ("agent", "Your fare includes lounge access in Doha"),
    ("user", "One more thing what was my booking reference again"),
]

# Lab 8: invented results of two agents on tasks that take a skilled person t minutes. 1 = solved, 0 = not.
LONG_TASKS = {
    "agent 2025": [(1, 1), (2, 1), (4, 1), (4, 1), (8, 1), (8, 0), (15, 1), (15, 1), (30, 0), (30, 1),
                   (60, 0), (60, 1), (120, 0), (120, 0), (240, 0), (480, 0)],
    "agent 2026": [(1, 1), (2, 1), (4, 1), (4, 1), (8, 1), (8, 1), (15, 1), (15, 1), (30, 1), (30, 1),
                   (60, 1), (60, 0), (120, 1), (120, 0), (240, 0), (480, 0)],
}
# Expert graders compare the agent's deliverable with a professional's: win, tie or loss for the agent.
PAIRWISE = ["win", "loss", "tie", "loss", "win", "loss", "loss", "tie", "win", "loss", "win", "loss"]
