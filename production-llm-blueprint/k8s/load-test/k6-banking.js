// Load test for the banking agent (step 14). Start with the mock model (no cost), then a short run
// against the real model. The stages climb to the peak that the 1 million user capacity model gives.
//
//   k6 run -e BASE_URL=https://agent.example.com -e TOKEN="$TOKEN" k6-banking.js
//   k6 run -e BASE_URL=... -e TOKEN=... -e PEAK_RPS=130 -e STEP_MINUTES=5 k6-banking.js
//
// TOKEN is an access token with the agent:chat scope from your identity provider (never a real
// customer's token). Read the results as percentiles and error rates against the SLOs in step 15.
import http from "k6/http";
import { check } from "k6";
import { Trend } from "k6/metrics";

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8080";
const TOKEN = __ENV.TOKEN || "";
const PEAK = Number(__ENV.PEAK_RPS || 130);         // turns per second at the busiest minute
const STEP = `${Number(__ENV.STEP_MINUTES || 3)}m`;

const turnLatency = new Trend("turn_latency_ms", true);

export const options = {
  scenarios: {
    step_load: {
      executor: "ramping-arrival-rate",              // fixed arrivals per second, like real users
      startRate: Math.max(1, Math.round(PEAK * 0.1)),
      timeUnit: "1s",
      preAllocatedVUs: PEAK * 4,
      maxVUs: PEAK * 12,
      stages: [
        { target: Math.round(PEAK * 0.25), duration: STEP },
        { target: Math.round(PEAK * 0.5), duration: STEP },
        { target: PEAK, duration: STEP },
        { target: Math.round(PEAK * 1.5), duration: STEP }, // past the peak: where is the knee?
        { target: 0, duration: "1m" },
      ],
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.01"],                    // under 1% errors (429 counts: it is a failure for a user)
    turn_latency_ms: ["p(95)<8000"],                   // the banking p95 latency SLO
  },
};

const QUESTIONS = [
  "What is my balance?",
  "Show my last five transactions",
  "What are your branch opening hours?",
  "How do I freeze my card?",
  "What is the interest rate on the savings account?",
];

export default function bankingTurn() {
  const session = `load-${__VU}-${__ITER}`;
  const body = JSON.stringify({
    session_id: session,
    message: QUESTIONS[__ITER % QUESTIONS.length],
  });
  const res = http.post(`${BASE_URL}/chat`, body, {
    headers: { "content-type": "application/json", authorization: `Bearer ${TOKEN}` },
    timeout: "30s",
  });
  turnLatency.add(res.timings.duration);
  check(res, { "status is 200": (r) => r.status === 200 });
}
