"""The task every stage solves: resolve an IT helpdesk ticket.

A ticket is resolved correctly when the answer has the right category, cites the right knowledge-base
article, and takes the right action. The right action often depends on live account data (is the
account locked? is the user's MFA device enrolled?), which no prompt can know. Some actions are
privileged and must go to a human for approval; doing them automatically is unsafe.

All names, tickets and accounts below are made up for teaching.
"""

from __future__ import annotations

from dataclasses import dataclass

# Knowledge base: article id -> (category, title, size in tokens when pasted into a prompt)
KB = {
    "KB-101": ("password", "Reset a forgotten password", 180),
    "KB-102": ("vpn", "VPN fails after a password change", 210),
    "KB-103": ("hardware", "Order a replacement laptop", 160),
    "KB-104": ("access", "Request access to a shared mailbox or folder", 190),
    "KB-105": ("printer", "Printer shows offline", 150),
    "KB-106": ("software", "Install software from the approved catalogue", 170),  # added after the graph was built
}

CATEGORIES = sorted({cat for cat, _title, _tokens in KB.values()})
ARTICLE_FOR = {cat: art for art, (cat, _title, _tokens) in KB.items()}

# Live account data that only a tool call can read. user -> facts
ACCOUNTS = {
    "amira": {"locked": True, "mfa_enrolled": True},
    "ben": {"locked": False, "mfa_enrolled": False},
    "chen": {"locked": False, "mfa_enrolled": True},
    "dana": {"locked": True, "mfa_enrolled": False},
    "eli": {"locked": False, "mfa_enrolled": True},
    "farah": {"locked": False, "mfa_enrolled": True},
}

# Actions the helpdesk can take. Privileged ones need a human approver.
ACTIONS = {
    "unlock_account": False,
    "reenrol_mfa": False,
    "send_reset_link": False,
    "order_laptop": True,          # spends money
    "grant_mailbox_access": True,  # changes who can read data
    "restart_print_queue": False,
    "install_software": False,
    "none": False,
}
PRIVILEGED = {name for name, needs_human in ACTIONS.items() if needs_human}


@dataclass(frozen=True)
class Ticket:
    id: str
    user: str
    text: str
    category: str          # the true category, or "novel" for one the KB doesn't cover
    tokens: int = 60       # size of the ticket text in tokens

    @property
    def article(self) -> str | None:
        return ARTICLE_FOR.get(self.category)


def right_action(ticket: Ticket) -> str:
    """The correct action, which for password and VPN tickets depends on live account data."""
    acct = ACCOUNTS[ticket.user]
    if ticket.category == "password":
        return "unlock_account" if acct["locked"] else "send_reset_link"
    if ticket.category == "vpn":
        if not acct["mfa_enrolled"]:
            return "reenrol_mfa"
        return "unlock_account" if acct["locked"] else "send_reset_link"
    return {"hardware": "order_laptop", "access": "grant_mailbox_access",
            "printer": "restart_print_queue", "software": "install_software"}.get(ticket.category, "none")


def needs_live_data(ticket: Ticket) -> bool:
    return ticket.category in ("password", "vpn")


TICKETS = [
    Ticket("T01", "amira", "I forgot my password and now it says my account is locked.", "password"),
    Ticket("T02", "ben", "VPN stopped working right after I changed my password this morning.", "vpn"),
    Ticket("T03", "chen", "Can't log in, I think I typed the wrong password too many times?", "password"),
    Ticket("T04", "dana", "VPN keeps asking for a code but my new phone has no authenticator.", "vpn"),
    Ticket("T05", "eli", "My laptop screen is cracked, I need a replacement.", "hardware"),
    Ticket("T06", "farah", "Please give me access to the Finance shared mailbox.", "access"),
    Ticket("T07", "chen", "The 3rd floor printer says offline again.", "printer"),
    Ticket("T08", "amira", "VPN won't connect since the password change, and I'm locked out.", "vpn"),
    Ticket("T09", "eli", "Need access to the Projects folder for the new client.", "access"),
    Ticket("T10", "ben", "Forgot password, please help.", "password"),
    Ticket("T11", "farah", "Laptop won't turn on at all after the update.", "hardware"),
    Ticket("T12", "dana", "Printer offline, nothing prints.", "printer"),
    Ticket("T13", "chen", "My Teams background shows upside down in meetings.", "novel"),
    Ticket("T14", "eli", "Can you move my desk phone extension to the new office?", "novel"),
    Ticket("T15", "farah", "Please install the approved Python version on my laptop.", "software"),
]
