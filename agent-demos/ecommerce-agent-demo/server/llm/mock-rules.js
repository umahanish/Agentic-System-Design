// Keyword rules for the mock LLM (mock-llm.js). Used only when no API key is
// set or AGENT_MOCK=true. With Claude, routing and tool choice come from the
// tool descriptions instead, and none of this file is read.

module.exports = {
  "routing": {
    "orders_agent": [
      "order",
      "package",
      "shipment",
      "track",
      "where's my",
      "delivery status"
    ],
    "wallet_agent": [
      "wallet",
      "rewards",
      "points",
      "store credit"
    ],
    "returns_agent": [
      "return",
      "refund",
      "pickup",
      "delivery address",
      "deliver to"
    ]
  },
  "tools": {
    "track_shipment": {
      "keywords": [
        "track",
        "tracking",
        "carrier",
        "shipment"
      ],
      "params": {}
    },
    "order_status": {
      "keywords": [
        "order",
        "package",
        "status",
        "where"
      ],
      "params": {}
    },
    "rewards_points": {
      "keywords": [
        "rewards",
        "points"
      ],
      "params": {}
    },
    "wallet_balance": {
      "keywords": [
        "wallet",
        "balance",
        "credit"
      ],
      "params": {}
    },
    "change_delivery_address": {
      "keywords": [
        "delivery address",
        "deliver to"
      ],
      "params": {
        "new_address": {
          "type": "string",
          "pattern": "(?:address|deliver) to (.+)$"
        }
      }
    },
    "issue_refund": {
      "keywords": [
        "refund"
      ],
      "params": {
        "amount": {
          "type": "number"
        }
      }
    },
    "schedule_return_pickup": {
      "keywords": [
        "return",
        "pickup"
      ],
      "params": {}
    }
  },
  "confirmFirst": {
    "tool": "schedule_return_pickup",
    "keyword": "address"
  },
  "clarify": "I can help with orders, wallet, returns. What would you like to do?"
};
