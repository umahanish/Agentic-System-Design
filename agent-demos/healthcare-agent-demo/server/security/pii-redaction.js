// Step 9-10: "The identity number that shouldn't leave the hospital"
//
// If that text goes straight into a prompt sent to a third-party LLM API, it
// has left CareBridge Health's infrastructure. This module:
//   1. Detects likely PII with regexes (a real system adds an NER model or
//      a service such as Presidio or Amazon Comprehend).
//   2. Redacts it.
//   3. Reports what it found, so the router sends that turn to the
//      self-hosted model instead (llm-router.js, coordinator-agent.js).
//
// Watch out for false positives: a plain amount like "500000" must NOT look
// like a one-time code, or ordinary requests get sent to the local stub.
// That's why the OTP pattern needs a word like "OTP" or "code" next to it.

const PII_PATTERNS = [
  { name: "card_number", regex: /\b(?:\d[ -]?){13,19}\b/g },
  { name: "otp_code", regex: /\b(?:otp|one[- ]time code|verification code|pin)\b\D{0,15}\d{4,8}\b/gi },
  { name: "ssn", regex: /\b\d{3}-\d{2}-\d{4}\b/g },
  { name: "medical_record_number", regex: /\bMRN[- :]?\d{6,10}\b/gi }
];

function detectAndRedact(text) {
  if (!text) return { redactedText: text, piiFound: [] };
  let redactedText = String(text);
  const piiFound = [];

  for (const { name, regex } of PII_PATTERNS) {
    regex.lastIndex = 0;
    redactedText = redactedText.replace(regex, match => {
      piiFound.push({ type: name, sample: maskMiddle(match) });
      return `[REDACTED_${name.toUpperCase()}]`;
    });
  }
  return { redactedText, piiFound };
}

function maskMiddle(value) {
  const chars = value.replace(/[^A-Za-z0-9]/g, "");
  if (chars.length < 8) return "****";
  return `${chars.slice(0, 2)}******${chars.slice(-2)}`;
}

module.exports = { detectAndRedact, PII_PATTERNS };
