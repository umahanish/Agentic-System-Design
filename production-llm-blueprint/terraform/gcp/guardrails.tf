# Step 10: a Model Armor template. The agent sends each prompt and each answer to it
# (sanitizeUserPrompt and sanitizeModelResponse, see guardrails/cloud_guardrails.py).
resource "google_model_armor_template" "bank" {
  location    = var.region
  template_id = "${local.prefix}-bank"

  filter_config {
    rai_settings {
      dynamic "rai_filters" {
        for_each = ["HATE_SPEECH", "HARASSMENT", "DANGEROUS", "SEXUALLY_EXPLICIT"]
        content {
          filter_type      = rai_filters.value
          confidence_level = "MEDIUM_AND_ABOVE"
        }
      }
    }
    pi_and_jailbreak_filter_settings {
      filter_enforcement = "ENABLED"
      confidence_level   = "MEDIUM_AND_ABOVE"
    }
    malicious_uri_filter_settings {
      filter_enforcement = "ENABLED"
    }
    sdp_settings {
      basic_config {
        filter_enforcement = "ENABLED" # Sensitive Data Protection: card numbers and other PII
      }
    }
  }

  depends_on = [google_project_service.apis]
}
