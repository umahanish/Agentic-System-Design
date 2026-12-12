// Keyword rules for the mock LLM (mock-llm.js). Used only when no API key is
// set or AGENT_MOCK=true. With Claude, routing and tool choice come from the
// tool descriptions instead, and none of this file is read.

module.exports = {
  "routing": {
    "accounts_agent": [
      "balance"
    ],
    "transaction_agent": [
      "transaction",
      "statement",
      "spent",
      "charge"
    ],
    "service_agent": [
      "address",
      "cheque",
      "check book",
      "kyc",
      "credit limit",
      "limit"
    ]
  },
  "tools": {
    "balance_enquiry": {
      "keywords": [
        "balance"
      ],
      "params": {}
    },
    "transaction_details": {
      "keywords": [
        "transaction",
        "spent",
        "charge"
      ],
      "params": {}
    },
    "statement_request": {
      "keywords": [
        "statement"
      ],
      "params": {
        "period": {
          "type": "string",
          "pattern": "for (?:the )?(.+)$"
        }
      }
    },
    "change_of_address": {
      "keywords": [
        "change my address",
        "new address",
        "address to"
      ],
      "params": {
        "new_address": {
          "type": "string",
          "pattern": "address to (.+)$"
        }
      }
    },
    "cheque_book_request": {
      "keywords": [
        "cheque",
        "check book"
      ],
      "params": {}
    },
    "kyc_update": {
      "keywords": [
        "kyc"
      ],
      "params": {}
    },
    "increase_credit_limit": {
      "keywords": [
        "credit limit",
        "limit"
      ],
      "params": {
        "new_limit": {
          "type": "number"
        }
      }
    }
  },
  "confirmFirst": {
    "tool": "cheque_book_request",
    "keyword": "address"
  },
  "clarify": "I can help with accounts, transaction, service. What would you like to do?"
};
