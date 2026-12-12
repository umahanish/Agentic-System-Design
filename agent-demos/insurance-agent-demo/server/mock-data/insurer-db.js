// SecureLife Insurance's system of record, as mock data.
//
// Everything here is made up for teaching. In production this is the
// insurer's real core systems, reached only through the MCP servers.

// DEMO MODE: a real deployment sends a fresh one-time code by SMS or an
// authenticator app and never shows it. See README "Demo mode".
const DEMO_OTP = "232144";

const users = [
  {
    "username": "emma",
    "userId": "u1",
    "name": "Emma",
    "role": "policyholder",
    "permissions": [
      "claims_self_service"
    ],
    "maxSelfServiceClaim": 5000,
    "policy": {
      "number": "HO-2291-7781",
      "type": "Homeowners",
      "coverage": "Dwelling up to USD 350,000; personal property up to USD 100,000",
      "deductible": 1000,
      "deductibleMet": 400,
      "renewal": "2027-03-01"
    },
    "claims": [
      {
        "id": "CLM-55810",
        "status": "Adjuster assigned, inspection on 2026-12-16",
        "amount": 3200,
        "note": "Roof leak after the storm on 2026-12-04."
      },
      {
        "id": "CLM-49102",
        "status": "Paid 2025-08-19",
        "amount": 850,
        "note": "Burst pipe under the sink."
      }
    ],
    "beneficiary": "Daniel Clarke",
    "address": "17 Harbor Lane, Tampa, FL 33602"
  },
  {
    "username": "raj",
    "userId": "u2",
    "name": "Raj",
    "role": "policyholder",
    "permissions": [],
    "maxSelfServiceClaim": 0,
    "policy": {
      "number": "AU-7740-1123",
      "type": "Auto",
      "coverage": "Liability USD 100,000 / 300,000; collision with USD 500 deductible",
      "deductible": 500,
      "deductibleMet": 0,
      "renewal": "2027-06-15"
    },
    "claims": [
      {
        "id": "CLM-60233",
        "status": "Under review",
        "amount": 1900,
        "note": "Rear bumper damage in a parking lot."
      }
    ],
    "beneficiary": "Meena Patel",
    "address": "5 Lakeview Drive, Orlando, FL 32801"
  },
  {
    "username": "ana",
    "userId": "s1",
    "name": "Ana",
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
