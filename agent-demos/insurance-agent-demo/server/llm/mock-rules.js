// Keyword rules for the mock LLM (mock-llm.js). Used only when no API key is
// set or AGENT_MOCK=true. With Claude, routing and tool choice come from the
// tool descriptions instead, and none of this file is read.

module.exports = {
  "routing": {
    "policy_agent": [
      "policy",
      "cover",
      "coverage",
      "deductible",
      "renewal"
    ],
    "claims_agent": [
      "claim status",
      "my claim",
      "claim history",
      "claims history"
    ],
    "service_agent": [
      "beneficiary",
      "id card",
      "insurance card",
      "file a",
      "new claim"
    ]
  },
  "tools": {
    "deductible_status": {
      "keywords": [
        "deductible"
      ],
      "params": {}
    },
    "policy_details": {
      "keywords": [
        "policy",
        "cover",
        "coverage",
        "renewal"
      ],
      "params": {}
    },
    "claim_history": {
      "keywords": [
        "history",
        "past",
        "previous"
      ],
      "params": {}
    },
    "claim_status": {
      "keywords": [
        "status",
        "claim"
      ],
      "params": {}
    },
    "update_beneficiary": {
      "keywords": [
        "beneficiary"
      ],
      "params": {
        "beneficiary_name": {
          "type": "string",
          "pattern": "beneficiary to (.+)$"
        }
      }
    },
    "request_id_card": {
      "keywords": [
        "id card",
        "insurance card"
      ],
      "params": {}
    },
    "file_claim": {
      "keywords": [
        "file a",
        "new claim"
      ],
      "params": {
        "amount": {
          "type": "number"
        }
      }
    }
  },
  "confirmFirst": {
    "tool": "request_id_card",
    "keyword": "address"
  },
  "clarify": "I can help with policy, claims, service. What would you like to do?"
};
