"""Small, fixed datasets for the labs. Every number is made up for teaching, and the same on every laptop."""

from __future__ import annotations

# Lab 1: a knowledge base for retrieval (RAG). id -> (title, text)
KB = {
    "KB01": ("Refunds for duplicate charges", "If your card was charged twice, we refund the double charge within 5 days."),
    "KB02": ("Reset your password", "Use the reset link on the login page to set a new password."),
    "KB03": ("Unlock a locked account", "After five failed sign in attempts the account is locked for 30 minutes."),
    "KB04": ("Track a delivery", "Use the tracking number in your order email to follow the parcel with the courier."),
    "KB05": ("Replace a cracked laptop screen", "Book a repair for a broken or cracked laptop screen at the IT desk."),
    "KB06": ("Report a phishing email", "Forward suspicious or phishing email to security and do not click links."),
    "KB07": ("Change your subscription", "Upgrade or cancel your subscription from the billing page. The price changes next invoice."),
    "KB08": ("Book business travel", "Book flights and hotels for a business trip in the travel portal."),
}

# Lab 2 and lab 10: labelled tickets for nearest neighbours. (text, intent)
TICKETS = [
    ("I was charged twice for my subscription", "billing"),
    ("Please refund the double payment on my card", "billing"),
    ("Where is my invoice for last month", "billing"),
    ("The price on my bill is wrong", "billing"),
    ("I want my money back", "billing"),
    ("Cancel my subscription and refund the fee", "billing"),
    ("I forgot my password", "access"),
    ("My account is locked after login attempts", "access"),
    ("The MFA code never arrives so I cannot sign in", "access"),
    ("VPN login fails with my username", "access"),
    ("Please reset my password today", "access"),
    ("Cannot log in to my account again", "access"),
    ("My laptop screen is cracked", "hardware"),
    ("The printer is broken again", "hardware"),
    ("Laptop battery dies in an hour", "hardware"),
    ("Keyboard keys are broken on my laptop", "hardware"),
    ("My monitor flickers and the screen is broken", "hardware"),
    ("The charger for my laptop is broken", "hardware"),
    ("My parcel has not arrived", "shipping"),
    ("Tracking says shipped but no delivery yet", "shipping"),
    ("The courier left my package at the wrong address", "shipping"),
    ("My order is late", "shipping"),
    ("Delivery is late again please help", "shipping"),
    ("Where is my package tracking number", "shipping"),
    # harder ones: two topics in one ticket, labelled by the team that actually handled them
    ("I was charged for a late delivery", "shipping"),
    ("Account locked after my card payment failed", "access"),
    ("Invoice for the laptop repair is wrong", "billing"),
    ("Order cancelled but no refund yet", "billing"),
]

# Lab 3: tickets measured two ways, which move together: words in the ticket and minutes to resolve it.
TICKET_SIZE = [
    (12, 9.0), (18, 6.0), (25, 15.0), (30, 11.0), (34, 21.0), (41, 14.5),
    (47, 27.0), (52, 20.0), (58, 31.5), (63, 24.0), (70, 37.0), (76, 31.0),
]

# Lab 4: a prompt-injection detector in front of an agent, over 10,000 tool results.
INJECTION = {"prior": 0.005, "recall": 0.95, "false_positive_rate": 0.02, "volume": 10_000}
# ...and the classic spam filter: 30 emails, 3 spam; how often the word "invoice" appears in each group.
SPAM = {"emails": 30, "spam": 3, "spam_with_word": 2, "other_with_word": 3, "word": "invoice"}

# Lab 5: past tickets. x = how many times the customer had already contacted us, y = 1 if it went to a person.
ESCALATION = [
    (0, 0), (0, 0), (0, 0), (0, 0), (1, 0), (1, 0), (1, 0), (1, 1), (2, 0), (2, 0), (2, 1), (2, 0),
    (3, 1), (3, 0), (3, 1), (4, 1), (4, 1), (4, 0), (5, 1), (5, 1), (6, 1), (6, 1), (7, 1), (8, 1),
]

# Lab 7 to 9: output tokens of an answer and the time it took to stream (seconds). Roughly 0.4 s + 12 ms a token.
LATENCY = [
    (50, 0.75), (120, 2.30), (180, 2.20), (240, 3.85), (300, 3.60), (360, 5.35),
    (420, 4.95), (500, 7.10), (580, 6.80), (650, 8.95), (720, 8.50), (800, 10.30),
]

# Lab 10: new tickets the router has not seen.
NEW_TICKETS = [
    "Refund the double charge on my card please",
    "My password reset link does not work",
    "The laptop screen is cracked and I need it today",
    "Package tracking has not moved for a week",
    "Thanks for the help",
    "Suspicious email asks for my password and card",
    "I was charged for a delivery that never arrived",
    "Locked out of my account and charged twice urgent",
]
# How many earlier contacts each new ticket's customer has made (for the escalation model).
NEW_CONTACTS = [0, 1, 2, 5, 0, 1, 3, 6]
