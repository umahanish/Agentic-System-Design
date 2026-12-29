# F. Cloud Armor WAF rules against LLM token-drain attacks (cloud-armor.tf), Phase 4 step 1.
#
# Attach this policy to the backend service of the global external Application Load Balancer whose
# backend is Apigee (a Private Service Connect NEG to the Apigee instance). Cloud Armor runs at
# Google's edge, before a request reaches Apigee, GKE or the model, so a blocked request costs no tokens.
#
# A token-drain (or "denial of wallet") attack sends many, or very long, prompts so the model bill
# grows while real patients wait. The defences, in rule order:
#   1000  block request bodies over var.max_body_bytes                 (long-prompt drain)
#   1100  block chat calls that carry no bearer token                  (anonymous drain)
#   2000  throttle, then ban, any IP above var.chat_requests_per_minute (many-prompt drain)
#   2100  throttle per bearer token too, so one stolen token cannot drain from many IPs
#   3000  preconfigured OWASP rules (SQLi, XSS, LFI, RFI, RCE, scanners, protocol attacks)
#   4000  allow only the expected countries
#   Adaptive Protection learns normal traffic and proposes rules for layer 7 floods.
# Apigee repeats the size and quota checks per OAuth client (SMART on FHIR app) and per user.

locals {
  chat_path = "request.path.startsWith('/v1/chat')"
}

resource "google_compute_security_policy" "edge" {
  name        = "healthcare-agents-edge"
  description = "WAF and token-drain protection in front of Apigee"
  type        = "CLOUD_ARMOR"

  adaptive_protection_config {
    layer_7_ddos_defense_config {
      enable          = true
      rule_visibility = "STANDARD"
    }
  }

  advanced_options_config {
    json_parsing = "STANDARD" # the WAF reads JSON bodies field by field, not as one string
    log_level    = "NORMAL"   # VERBOSE would log matched body text, which can contain PHI
    json_custom_config {
      content_types = ["application/json", "application/fhir+json"]
    }
  }

  # 1000: long-prompt drain. Content-Length is checked here; Apigee checks the real body size too.
  rule {
    action      = "deny(413)"
    priority    = 1000
    description = "Request body larger than the chat API accepts"
    match {
      expr {
        expression = "${local.chat_path} && has(request.headers['content-length']) && int(request.headers['content-length']) > ${var.max_body_bytes}"
      }
    }
  }

  # 1100: anonymous drain. Apigee validates the token; this only refuses requests that carry none.
  rule {
    action      = "deny(401)"
    priority    = 1100
    description = "Chat call without a bearer token"
    match {
      expr {
        expression = "${local.chat_path} && !(has(request.headers['authorization']) && request.headers['authorization'].startsWith('Bearer '))"
      }
    }
  }

  # 2000: many-prompt drain from one IP: throttle above the limit, ban for 10 minutes if it keeps on.
  rule {
    action      = "rate_based_ban"
    priority    = 2000
    description = "Per-IP chat rate limit with a temporary ban"
    match {
      expr {
        expression = local.chat_path
      }
    }
    rate_limit_options {
      conform_action   = "allow"
      exceed_action    = "deny(429)"
      enforce_on_key   = "IP"
      ban_duration_sec = 600
      rate_limit_threshold {
        count        = var.chat_requests_per_minute
        interval_sec = 60
      }
      ban_threshold {
        count        = var.chat_requests_per_minute * 5
        interval_sec = 300
      }
    }
  }

  # 2100: the same limit per bearer token (one stolen token spread over many IPs).
  rule {
    action      = "throttle"
    priority    = 2100
    description = "Per-token chat rate limit"
    match {
      expr {
        expression = local.chat_path
      }
    }
    rate_limit_options {
      conform_action = "allow"
      exceed_action  = "deny(429)"
      enforce_on_key_configs {
        enforce_on_key_type = "HTTP_HEADER"
        enforce_on_key_name = "authorization"
      }
      rate_limit_threshold {
        count        = var.chat_requests_per_minute
        interval_sec = 60
      }
    }
  }

  # 3000-3700: OWASP Core Rule Set 4.22 at sensitivity 1 (fewest false positives); raise it after tuning.
  # List the sets your project has with `gcloud compute security-policies list-preconfigured-expression-sets`.
  dynamic "rule" {
    for_each = {
      3000 = "sqli-v422-stable"
      3100 = "xss-v422-stable"
      3200 = "lfi-v422-stable"
      3300 = "rfi-v422-stable"
      3400 = "rce-v422-stable"
      3500 = "scannerdetection-v422-stable"
      3600 = "protocolattack-v422-stable"
      3700 = "sessionfixation-v422-stable"
    }
    content {
      action      = "deny(403)"
      priority    = rule.key
      description = "OWASP CRS rule set ${rule.value}"
      match {
        expr {
          expression = "evaluatePreconfiguredWaf('${rule.value}', {'sensitivity': 1})"
        }
      }
    }
  }

  # 4000: geography. Patients abroad can still use the hospital's other channels.
  dynamic "rule" {
    for_each = length(var.allowed_regions) > 0 ? [1] : []
    content {
      action      = "deny(403)"
      priority    = 4000
      description = "Outside the allowed countries"
      match {
        expr {
          expression = "!(${join(" || ", [for c in var.allowed_regions : "origin.region_code == '${c}'"])})"
        }
      }
    }
  }

  rule {
    action      = "allow"
    priority    = 2147483647
    description = "Default: allow what passed every rule above"
    match {
      versioned_expr = "SRC_IPS_V1"
      config {
        src_ip_ranges = ["*"]
      }
    }
  }
}

# TLS 1.2 or later with modern ciphers only, for the HTTPS proxy of the same load balancer.
resource "google_compute_ssl_policy" "modern" {
  name            = "healthcare-agents-tls"
  profile         = "RESTRICTED"
  min_tls_version = "TLS_1_2"
}

output "security_policy" {
  description = "Set this on the load balancer's backend service (security_policy argument)."
  value       = google_compute_security_policy.edge.self_link
}
