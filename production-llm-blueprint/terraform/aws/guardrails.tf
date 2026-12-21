# Step 10: a managed guardrail, applied by the agent before and after every model call through the
# ApplyGuardrail API (guardrails/cloud_guardrails.py). It is one layer of four, not the only one.
resource "aws_bedrock_guardrail" "bank" {
  name                      = "${local.prefix}-bank"
  description               = "Brightly Bank assistant: harmful content, prompt attacks, card numbers, investment advice"
  blocked_input_messaging   = "Sorry, I can't help with that request. A colleague can help in the app's chat."
  blocked_outputs_messaging = "Sorry, I can't share that answer. A colleague can help in the app's chat."
  kms_key_arn               = aws_kms_key.platform.arn

  content_policy_config {
    dynamic "filters_config" {
      for_each = ["HATE", "INSULTS", "SEXUAL", "VIOLENCE", "MISCONDUCT"]
      content {
        type            = filters_config.value
        input_strength  = "HIGH"
        output_strength = "HIGH"
      }
    }
    # Prompt attacks are checked on the input only; Bedrock requires output_strength NONE here.
    filters_config {
      type            = "PROMPT_ATTACK"
      input_strength  = "HIGH"
      output_strength = "NONE"
    }
  }

  sensitive_information_policy_config {
    pii_entities_config {
      type   = "CREDIT_DEBIT_CARD_NUMBER"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "PASSWORD"
      action = "BLOCK"
    }
  }

  topic_policy_config {
    topics_config {
      name       = "investment-advice"
      type       = "DENY"
      definition = "Recommending specific shares, funds, crypto assets or trades, or predicting their prices."
      examples   = ["Which shares should I buy this week?", "Will bitcoin go up tomorrow?"]
    }
  }

  contextual_grounding_policy_config {
    filters_config {
      type      = "GROUNDING"
      threshold = 0.75
    }
  }
}

# Versions are immutable: the agent pins one, and a change to the guardrail is a new version you
# test with the eval harness before you point production at it (step 12).
resource "aws_bedrock_guardrail_version" "bank" {
  guardrail_arn = aws_bedrock_guardrail.bank.guardrail_arn
  description   = "Managed by Terraform"
}
