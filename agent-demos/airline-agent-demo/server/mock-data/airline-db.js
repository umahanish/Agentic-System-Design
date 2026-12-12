// SkyWay Air's system of record, as mock data.
//
// Everything here is made up for teaching. In production this is the
// airline's real core systems, reached only through the MCP servers.

// DEMO MODE: a real deployment sends a fresh one-time code by SMS or an
// authenticator app and never shows it. See README "Demo mode".
const DEMO_OTP = "232144";

const users = [
  {
    "username": "aisha",
    "userId": "u1",
    "name": "Aisha",
    "role": "passenger",
    "permissions": [
      "compensation_self_service"
    ],
    "maxSelfServiceCompensation": 200,
    "tier": "Gold",
    "booking": {
      "pnr": "QX7P2L",
      "flight": "SW 214",
      "route": "JFK to LHR",
      "departs": "2026-12-20 19:05",
      "seat": "14C",
      "status": "Delayed 3h 10m, new departure 22:15, gate B22"
    },
    "miles": 48250,
    "milesHistory": [
      {
        "date": "2026-11-30",
        "desc": "Flight SW 118 BOS-JFK",
        "miles": 1250
      },
      {
        "date": "2026-11-12",
        "desc": "Hotel partner stay",
        "miles": 2000
      }
    ],
    "email": "a.k***@oldmail.example",
    "phone": "+1 *** *** 0142"
  },
  {
    "username": "tom",
    "userId": "u2",
    "name": "Tom",
    "role": "passenger",
    "permissions": [],
    "maxSelfServiceCompensation": 0,
    "tier": "Basic",
    "booking": {
      "pnr": "LM3R8T",
      "flight": "SW 502",
      "route": "ORD to MIA",
      "departs": "2026-12-19 07:40",
      "seat": "31E",
      "status": "On time, gate C7"
    },
    "miles": 3120,
    "milesHistory": [
      {
        "date": "2026-10-02",
        "desc": "Flight SW 502 ORD-MIA",
        "miles": 1200
      }
    ],
    "email": "t.r***@mail.example",
    "phone": "+1 *** *** 9917"
  },
  {
    "username": "lee",
    "userId": "s1",
    "name": "Lee",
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
