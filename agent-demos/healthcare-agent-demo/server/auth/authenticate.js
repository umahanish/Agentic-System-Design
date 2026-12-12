// Step 6: Authentication, "Who are you?"
//
// The identity provider issues a JWT after login. This middleware answers
// ONE question: is this a valid, unexpired token, and whose is it? It says
// nothing about what that person may do. That is Step 7 (authorize.js), a
// deliberately separate concern.
//
// Production swap: replace issueToken() with your OIDC provider (Okta,
// Entra ID, Auth0, Cognito) and verify RS256 tokens against its JWKS URL.
// See ../../../../00-reference-architecture/05-production-readiness.md.

const jwt = require("jsonwebtoken");

const JWT_SECRET = process.env.JWT_SECRET || "demo-only-secret-change-me-in-env";
const ISSUER = "healthcare-agent-demo";
const AUDIENCE = "healthcare-agent-api";

function authenticate(req, res, next) {
  const header = req.headers.authorization || "";
  const token = header.startsWith("Bearer ") ? header.slice(7) : null;
  if (!token) {
    return res.status(401).json({ error: "Missing bearer token. Log in via POST /api/auth/login first." });
  }
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ["HS256"], issuer: ISSUER, audience: AUDIENCE });
    req.user = { userId: payload.sub, username: payload.username, role: payload.role };
    next();
  } catch (e) {
    return res.status(401).json({ error: "Invalid or expired token." });
  }
}

// Role gate for staff-only endpoints (for example deciding approvals).
function requireRole(role) {
  return (req, res, next) => {
    if (!req.user || req.user.role !== role) {
      return res.status(403).json({ error: `Only ${role} users can do this.` });
    }
    next();
  };
}

function issueToken(user) {
  return jwt.sign(
    { sub: user.userId, username: user.username, role: user.role },
    JWT_SECRET,
    { algorithm: "HS256", expiresIn: "2h", issuer: ISSUER, audience: AUDIENCE }
  );
}

module.exports = { authenticate, requireRole, issueToken, JWT_SECRET };
