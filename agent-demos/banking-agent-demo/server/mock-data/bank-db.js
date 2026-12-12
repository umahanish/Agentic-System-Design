// Brightly Bank's system of record, as mock data.
//
// Everything here is made up for teaching. In production this is the
// bank's real core systems, reached only through the MCP servers.

// DEMO MODE: a real deployment sends a fresh one-time code by SMS or an
// authenticator app and never shows it. See README "Demo mode".
const DEMO_OTP = "232144";

const users = [
  {
    "username": "john",
    "userId": "u1",
    "name": "John",
    "role": "customer",
    "permissions": [
      "credit_limit_self_service"
    ],
    "selfServiceCreditLimitMax": 200000,
    "account": {
      "accountNumber": "•••• 4821",
      "balance": 84520.5,
      "currency": "INR",
      "creditLimit": 100000
    },
    "transactions": [
      {
        "date": "2026-12-08",
        "desc": "Amazon",
        "amount": -1200
      },
      {
        "date": "2026-12-05",
        "desc": "Payroll deposit",
        "amount": 65000
      },
      {
        "date": "2026-12-03",
        "desc": "Electricity bill",
        "amount": -2100
      },
      {
        "date": "2026-12-01",
        "desc": "ATM withdrawal",
        "amount": -5000
      }
    ],
    "address": "12 MG Road, Bengaluru, 560001"
  },
  {
    "username": "sanjay",
    "userId": "u2",
    "name": "Sanjay",
    "role": "customer",
    "permissions": [],
    "selfServiceCreditLimitMax": 0,
    "account": {
      "accountNumber": "•••• 7734",
      "balance": 18200,
      "currency": "INR",
      "creditLimit": 50000
    },
    "transactions": [
      {
        "date": "2026-12-08",
        "desc": "Amazon",
        "amount": -1200
      },
      {
        "date": "2026-12-02",
        "desc": "Netflix",
        "amount": -649
      }
    ],
    "address": "44 Park Street, Kolkata, 700016"
  },
  {
    "username": "meera",
    "userId": "s1",
    "name": "Meera",
    "role": "staff",
    "permissions": []
  }
];

function getUser(username) {
  const name = String(username || "").trim().toLowerCase();
  return users.find(u => u.username === name) || null;
}

function getUserById(userId) {
  return users.find(u => u.userId === userId) || null;
}

module.exports = { users, getUser, getUserById, DEMO_OTP };
