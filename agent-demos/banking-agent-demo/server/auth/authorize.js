// Step 7: Authorization, "what is this person allowed to do?"
//
// John and Sanjay log in the exact same way, but only John's policy allows a self-service credit-limit increase, and only up to 200000. Above that a human signs off. Enforced in code, never left to the model to "decide".
//
// Authentication (Step 6) only says WHO is calling. This policy says WHAT they
// may do, checked in code before every tool call, whatever the model asked for.
//
//   stepUp      -> needs a fresh one-time code (OTP) first
//   permission  -> the account must hold this permission, otherwise deny
//   approval    -> above the person's own ceiling, a human signs off (HITL)
//
// A tool that isn't in the policy is denied by default.

const { getUserById } = require("../mock-data/bank-db");

const POLICY = {
  "balance_enquiry": {},
  "transaction_details": {},
  "statement_request": {},
  "change_of_address": {
    "stepUp": true
  },
  "cheque_book_request": {},
  "kyc_update": {
    "stepUp": true
  },
  "increase_credit_limit": {
    "stepUp": true,
    "permission": "credit_limit_self_service",
    "approval": {
      "field": "new_limit",
      "ceilingKey": "selfServiceCreditLimitMax"
    }
  }
};

const LABELS = { "increase_credit_limit": "a credit-limit increase" };

function checkAuthorization({ userId, toolName, input = {}, stepUpVerified = false }) {
  const user = getUserById(userId);
  if (!user) return { decision: "deny", reason: "Unknown user." };
  if (user.role === "staff") {
    return { decision: "deny", reason: "Staff accounts use the approvals panel, not the customer assistant." };
  }

  const rule = POLICY[toolName];
  if (!rule) {
    return { decision: "deny", reason: `${toolName} is not in the authorization policy, so it is denied by default.` };
  }

  if (rule.permission && !(user.permissions || []).includes(rule.permission)) {
    const what = LABELS[toolName] || toolName.replace(/_/g, " ");
    return {
      decision: "deny",
      reason: `This account does not have permission to request ${what} through self-service. A member of staff can help with it.`
    };
  }

  if (rule.stepUp && !stepUpVerified) {
    return { decision: "step_up_required", reason: `${toolName} needs a one-time code first.` };
  }

  if (rule.approval) {
    const value = Number(input[rule.approval.field]);
    if (!Number.isFinite(value) || value <= 0) {
      return { decision: "deny", reason: `${toolName} needs a valid ${rule.approval.field.replace(/_/g, " ")}.` };
    }
    const ceiling = Number(user[rule.approval.ceilingKey] || 0);
    if (value > ceiling) {
      return {
        decision: "approval_required",
        reason: `${value} is above this account's self-service limit of ${ceiling}.`
      };
    }
  }

  return { decision: "allow", reason: "Allowed by policy." };
}

module.exports = { checkAuthorization, POLICY };
