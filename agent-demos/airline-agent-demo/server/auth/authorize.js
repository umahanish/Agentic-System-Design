// Step 7: Authorization, "what is this person allowed to do?"
//
// Aisha and Tom log in the exact same way, but only Aisha's Gold policy allows self-service delay compensation, and only up to 200 USD. Above that a supervisor signs off. Enforced in code, never left to the model.
//
// Authentication (Step 6) only says WHO is calling. This policy says WHAT they
// may do, checked in code before every tool call, whatever the model asked for.
//
//   stepUp      -> needs a fresh one-time code (OTP) first
//   permission  -> the account must hold this permission, otherwise deny
//   approval    -> above the person's own ceiling, a human signs off (HITL)
//
// A tool that isn't in the policy is denied by default.

const { getUserById } = require("../mock-data/airline-db");

const POLICY = {
  "booking_details": {},
  "flight_status": {},
  "miles_balance": {},
  "miles_history": {},
  "change_seat": {},
  "update_contact_phone": {
    "stepUp": true
  },
  "send_boarding_pass": {},
  "request_delay_compensation": {
    "stepUp": true,
    "permission": "compensation_self_service",
    "approval": {
      "field": "amount",
      "ceilingKey": "maxSelfServiceCompensation"
    }
  }
};

const LABELS = { "request_delay_compensation": "delay compensation" };

function checkAuthorization({ userId, toolName, input = {}, stepUpVerified = false }) {
  const user = getUserById(userId);
  if (!user) return { decision: "deny", reason: "Unknown user." };
  if (user.role === "staff") {
    return { decision: "deny", reason: "Staff accounts use the approvals panel, not the passenger assistant." };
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
