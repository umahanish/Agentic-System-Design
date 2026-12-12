// Keyword rules for the mock LLM (mock-llm.js). Used only when no API key is
// set or AGENT_MOCK=true. With Claude, routing and tool choice come from the
// tool descriptions instead, and none of this file is read.

module.exports = {
  "routing": {
    "appointments_agent": [
      "appointment",
      "follow-up",
      "follow up",
      "book",
      "schedule"
    ],
    "records_agent": [
      "lab",
      "result",
      "visit summary",
      "blood"
    ],
    "care_service_agent": [
      "pharmacy",
      "refill",
      "prescription",
      "medical records",
      "copy of my"
    ]
  },
  "tools": {
    "book_follow_up": {
      "keywords": [
        "book",
        "schedule",
        "follow-up",
        "follow up"
      ],
      "params": {
        "department": {
          "type": "string",
          "pattern": "with (?:the )?([A-Za-z]+)"
        }
      }
    },
    "upcoming_appointments": {
      "keywords": [
        "appointment",
        "next",
        "upcoming"
      ],
      "params": {}
    },
    "visit_summary": {
      "keywords": [
        "visit summary",
        "summary",
        "last visit"
      ],
      "params": {}
    },
    "lab_results": {
      "keywords": [
        "lab",
        "result",
        "blood"
      ],
      "params": {}
    },
    "change_pharmacy": {
      "keywords": [
        "change my pharmacy",
        "new pharmacy",
        "pharmacy to"
      ],
      "params": {
        "new_pharmacy": {
          "type": "string",
          "pattern": "pharmacy to (.+)$"
        }
      }
    },
    "mail_medical_records": {
      "keywords": [
        "medical records",
        "copy of my"
      ],
      "params": {}
    },
    "refill_prescription": {
      "keywords": [
        "refill",
        "prescription"
      ],
      "params": {
        "medication": {
          "type": "string",
          "pattern": "refill (?:of )?(?:my )?([A-Za-z]+)"
        },
        "days_supply": {
          "type": "number"
        }
      }
    }
  },
  "confirmFirst": {
    "tool": "mail_medical_records",
    "keyword": "address"
  },
  "clarify": "I can help with appointments, records, care service. What would you like to do?"
};
