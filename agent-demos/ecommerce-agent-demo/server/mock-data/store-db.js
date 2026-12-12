// ShopSphere's system of record, as mock data.
//
// Everything here is made up for teaching. In production this is the
// store's real core systems, reached only through the MCP servers.

// DEMO MODE: a real deployment sends a fresh one-time code by SMS or an
// authenticator app and never shows it. See README "Demo mode".
const DEMO_OTP = "232144";

const users = [
  {
    "username": "priya",
    "userId": "u1",
    "name": "Priya",
    "role": "customer",
    "permissions": [
      "refund_self_service"
    ],
    "maxSelfServiceRefund": 200,
    "orders": [
      {
        "id": "SS-10482",
        "item": "Noise-cancelling headphones",
        "total": 249.0,
        "status": "Out for delivery",
        "eta": "2026-12-13",
        "carrier": "UPS",
        "tracking": "1Z***9921",
        "sellerNote": "Thanks for your order!"
      },
      {
        "id": "SS-10377",
        "item": "Coffee grinder",
        "total": 59.0,
        "status": "Delivered 2026-12-01",
        "eta": "2026-12-01",
        "carrier": "USPS",
        "tracking": "94***1180",
        "sellerNote": ""
      }
    ],
    "wallet": 37.5,
    "rewards": 1240,
    "address": "221 Baker Street, Apt 4, Seattle, WA 98101"
  },
  {
    "username": "alex",
    "userId": "u2",
    "name": "Alex",
    "role": "customer",
    "permissions": [],
    "maxSelfServiceRefund": 0,
    "orders": [
      {
        "id": "SS-10511",
        "item": "Running shoes",
        "total": 129.0,
        "status": "Shipped",
        "eta": "2026-12-15",
        "carrier": "FedEx",
        "tracking": "77***4402",
        "sellerNote": ""
      }
    ],
    "wallet": 5.0,
    "rewards": 210,
    "address": "9 Pine Court, Austin, TX 78701"
  },
  {
    "username": "sam",
    "userId": "s1",
    "name": "Sam",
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
