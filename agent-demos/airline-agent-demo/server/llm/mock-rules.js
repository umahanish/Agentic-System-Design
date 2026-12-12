// Keyword rules for the mock LLM (mock-llm.js). Used only when no API key is
// set or AGENT_MOCK=true. With Claude, routing and tool choice come from the
// tool descriptions instead, and none of this file is read.

module.exports = {
  "routing": {
    "trip_agent": [
      "flight status",
      "my flight",
      "booking",
      "gate",
      "departure",
      "itinerary"
    ],
    "loyalty_agent": [
      "miles",
      "points",
      "loyalty"
    ],
    "service_agent": [
      "seat",
      "phone",
      "boarding pass",
      "compensation"
    ]
  },
  "tools": {
    "booking_details": {
      "keywords": [
        "booking",
        "pnr",
        "itinerary",
        "reference"
      ],
      "params": {}
    },
    "flight_status": {
      "keywords": [
        "status",
        "delay",
        "gate",
        "flight",
        "departure"
      ],
      "params": {}
    },
    "miles_history": {
      "keywords": [
        "history",
        "earned",
        "activity",
        "last"
      ],
      "params": {}
    },
    "miles_balance": {
      "keywords": [
        "miles",
        "points",
        "balance",
        "tier"
      ],
      "params": {}
    },
    "change_seat": {
      "keywords": [
        "seat"
      ],
      "params": {
        "seat": {
          "type": "string",
          "pattern": "seat (?:to )?(\\d{1,2}[A-Ka-k])"
        }
      }
    },
    "update_contact_phone": {
      "keywords": [
        "phone"
      ],
      "params": {
        "new_phone": {
          "type": "string",
          "pattern": "phone(?: number)? to (.+)$"
        }
      }
    },
    "send_boarding_pass": {
      "keywords": [
        "boarding pass"
      ],
      "params": {}
    },
    "request_delay_compensation": {
      "keywords": [
        "compensation"
      ],
      "params": {
        "amount": {
          "type": "number"
        }
      }
    }
  },
  "confirmFirst": {
    "tool": "send_boarding_pass",
    "keyword": "email"
  },
  "clarify": "I can help with trip, loyalty, service. What would you like to do?"
};
