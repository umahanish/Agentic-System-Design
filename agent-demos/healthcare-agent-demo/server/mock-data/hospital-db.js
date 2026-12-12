// CareBridge Health's system of record, as mock data.
//
// Everything here is made up for teaching. In production this is the
// hospital's real core systems, reached only through the MCP servers.

// DEMO MODE: a real deployment sends a fresh one-time code by SMS or an
// authenticator app and never shows it. See README "Demo mode".
const DEMO_OTP = "232144";

const users = [
  {
    "username": "maria",
    "userId": "u1",
    "name": "Maria",
    "role": "patient",
    "permissions": [
      "refill_self_service"
    ],
    "maxSelfServiceDays": 30,
    "patient": {
      "mrn": "•••• 4821",
      "primaryDoctor": "Dr. Patel"
    },
    "appointments": [
      {
        "date": "2026-12-18 09:30",
        "dept": "Cardiology",
        "doctor": "Dr. Patel",
        "location": "Building B, 2nd floor"
      },
      {
        "date": "2027-01-07 14:00",
        "dept": "Lab",
        "doctor": "Phlebotomy",
        "location": "Building A, ground floor"
      }
    ],
    "labs": [
      {
        "date": "2026-12-02",
        "test": "HbA1c",
        "value": "6.1 %",
        "note": "Slightly above range; your doctor will review it at your next visit."
      },
      {
        "date": "2026-12-02",
        "test": "LDL cholesterol",
        "value": "96 mg/dL",
        "note": "In range."
      }
    ],
    "lastVisit": "2026-11-20 with Dr. Patel: blood pressure check, medication unchanged.",
    "medications": [
      {
        "name": "lisinopril",
        "dose": "10 mg daily"
      }
    ],
    "pharmacy": "CVS, 210 Elm Street, Springfield",
    "address": "48 Oak Avenue, Springfield, IL 62701"
  },
  {
    "username": "david",
    "userId": "u2",
    "name": "David",
    "role": "patient",
    "permissions": [],
    "maxSelfServiceDays": 0,
    "patient": {
      "mrn": "•••• 7734",
      "primaryDoctor": "Dr. Okafor"
    },
    "appointments": [
      {
        "date": "2026-12-22 11:00",
        "dept": "Orthopedics",
        "doctor": "Dr. Okafor",
        "location": "Building C, 1st floor"
      }
    ],
    "labs": [
      {
        "date": "2026-11-28",
        "test": "Vitamin D",
        "value": "32 ng/mL",
        "note": "In range."
      }
    ],
    "lastVisit": "2026-11-28 with Dr. Okafor: knee follow-up.",
    "medications": [
      {
        "name": "metformin",
        "dose": "500 mg twice daily"
      }
    ],
    "pharmacy": "Walgreens, 9 Main Street, Springfield",
    "address": "3 River Road, Springfield, IL 62704"
  },
  {
    "username": "kim",
    "userId": "s1",
    "name": "Kim",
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
