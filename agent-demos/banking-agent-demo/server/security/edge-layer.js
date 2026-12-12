// Step 14: Edge layer security
//
// Everything behind this file assumes it is only called by legitimate,
// reasonably paced traffic. That assumption is enforced HERE, before a
// request reaches the coordinator, like a WAF and API gateway in front of a
// real deployment.

const rateLimit = require("express-rate-limit");

const chatRateLimiter = rateLimit({
  windowMs: 60 * 1000,
  max: Number(process.env.CHAT_RATE_LIMIT_PER_MINUTE || 30), // per IP
  standardHeaders: true,
  legacyHeaders: false,
  message: { error: "Too many requests. Please slow down (edge rate limit)." }
});

// In production this sits alongside:
//  - WAF rules (SQL injection and XSS payloads, bad IP ranges)
//  - DDoS protection (Cloudflare, AWS Shield, Cloud Armor)
//  - API gateway: token checks, per-user limits, request size and schema
//    validation (see ../../../../deploy/k8s/gateway/ in this repository)
function requestHygiene(req, res, next) {
  const MAX_MESSAGE_CHARS = 4000;
  const message = req.body && req.body.message;
  if (typeof message === "string" && message.length > MAX_MESSAGE_CHARS) {
    return res.status(413).json({ error: "Message too long." });
  }
  next();
}

function securityHeaders(req, res, next) {
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader("X-Frame-Options", "DENY");
  res.setHeader("Referrer-Policy", "no-referrer");
  next();
}

module.exports = { chatRateLimiter, requestHygiene, securityHeaders };
