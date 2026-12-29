# Phase 5, step 3: On-call SLO alert policies (Cloud Monitoring).
#
# Page a person only for what a person must fix now. Each alert names its runbook in the
# documentation block, so whoever is woken at 3 a.m. knows the first step.
#
# The agent metrics come from the orchestrator's /metrics endpoint (PodMonitoring in k8s-agents.yaml),
# queried with PromQL in Managed Service for Prometheus.

locals {
  runbook      = "01-healthcare/gcp-agentic-platform"
  error_budget = 1 - var.availability_slo
}

# 1. PHI reached a place it should not. One event is an incident: page at once, never auto-resolve
#    silently. The orchestrator counts drafts it blocked for containing PHI it was never given.
resource "google_monitoring_alert_policy" "phi_leak" {
  display_name = "PHI redaction failure (privacy incident)"
  combiner     = "OR"
  severity     = "CRITICAL"

  conditions {
    display_name = "Any redaction failure in 5 minutes"
    condition_prometheus_query_language {
      query               = "sum(increase(agent_phi_redaction_failures_total[5m])) > 0"
      duration            = "0s"
      evaluation_interval = "60s"
    }
  }

  notification_channels = var.notification_channels
  alert_strategy {
    auto_close = "604800s"
  }
  documentation {
    mime_type = "text/markdown"
    content   = "Privacy incident. Follow the PHI incident steps in ${local.runbook}/phase-5-observability-audit/README.md: freeze the logs, find the session in the audit vault, tell the privacy officer."
  }
}

# 2. Error budget burn: multi-window burn rate (fast: 2% of a 30-day budget in 1 hour).
resource "google_monitoring_alert_policy" "error_budget_fast_burn" {
  display_name = "Agent chat error budget: fast burn"
  combiner     = "AND"
  severity     = "ERROR"

  conditions {
    display_name = "Error ratio over 1 hour above 14.4x budget"
    condition_prometheus_query_language {
      query               = "sum(rate(agent_tool_errors_total[1h])) / clamp_min(sum(rate(agent_requests_total[1h])), 1e-9) > ${14.4 * local.error_budget}"
      duration            = "120s"
      evaluation_interval = "60s"
    }
  }
  conditions {
    display_name = "Error ratio over 5 minutes above 14.4x budget"
    condition_prometheus_query_language {
      query               = "sum(rate(agent_tool_errors_total[5m])) / clamp_min(sum(rate(agent_requests_total[5m])), 1e-9) > ${14.4 * local.error_budget}"
      duration            = "0s"
      evaluation_interval = "60s"
    }
  }

  notification_channels = var.notification_channels
  documentation {
    mime_type = "text/markdown"
    content   = "Tool calls are failing. Check the MCP FHIR server pods, the FHIR store status and VPC Service Controls denials. Runbook: ${local.runbook}/phase-5-observability-audit/README.md."
  }
}

# 3. Saturation: pods are full and scaling is not keeping up (Sunday-morning clinic rush).
resource "google_monitoring_alert_policy" "saturation" {
  display_name = "Agent orchestrator saturated"
  combiner     = "OR"
  severity     = "WARNING"

  conditions {
    display_name = "More than 10 in-flight chats per pod for 10 minutes"
    condition_prometheus_query_language {
      query               = "avg(agent_inflight_requests{namespace=\"agents\"}) > 10"
      duration            = "600s"
      evaluation_interval = "60s"
    }
  }

  notification_channels = var.notification_channels
  documentation {
    mime_type = "text/markdown"
    content   = "KEDA is at its maximum or nodes cannot be added. Check the ScaledObject, node pool limits and Gemini platform quota."
  }
}

# 4. A guardrail spike usually means an attack (prompt injection or token drain), not a bad model.
resource "google_monitoring_alert_policy" "guardrail_spike" {
  display_name = "Guardrail blocks spike (possible attack)"
  combiner     = "OR"
  severity     = "WARNING"

  conditions {
    display_name = "Blocks per minute three times last week's rate"
    condition_prometheus_query_language {
      query               = "sum(rate(agent_guardrail_blocks_total[10m])) > 3 * clamp_min(sum(rate(agent_guardrail_blocks_total[10m] offset 1w)), 0.01)"
      duration            = "300s"
      evaluation_interval = "60s"
    }
  }

  notification_channels = var.notification_channels
  documentation {
    mime_type = "text/markdown"
    content   = "Look at Cloud Armor logs for the source IPs and tokens, and tighten the rate limit in cloud-armor.tf if one client is responsible."
  }
}

# 5. Long-running tasks waiting: a prior authorization stuck for 15 minutes is noticed by staff.
resource "google_monitoring_alert_policy" "task_backlog" {
  display_name = "Agent task queue backlog"
  combiner     = "OR"
  severity     = "WARNING"

  conditions {
    display_name = "Oldest unacknowledged task older than 15 minutes"
    condition_threshold {
      filter          = "resource.type = \"pubsub_subscription\" AND resource.labels.subscription_id = \"agent-tasks-orchestrator\" AND metric.type = \"pubsub.googleapis.com/subscription/oldest_unacked_message_age\""
      comparison      = "COMPARISON_GT"
      threshold_value = 900
      duration        = "300s"
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MAX"
      }
    }
  }

  notification_channels = var.notification_channels
  documentation {
    mime_type = "text/markdown"
    content   = "Check the agent-worker ScaledObject and the worker logs for repeated failures on one task."
  }
}

# 6. Replica lag is the recovery point: above 5 minutes the Phase 6 RPO no longer holds.
resource "google_monitoring_alert_policy" "sql_replica_lag" {
  project      = var.data_project_id
  display_name = "Cloud SQL replica lag above RPO"
  combiner     = "OR"
  severity     = "ERROR"

  conditions {
    display_name = "Replica lag over 300 seconds"
    condition_threshold {
      filter          = "resource.type = \"cloudsql_database\" AND metric.type = \"cloudsql.googleapis.com/database/replication/replica_lag\""
      comparison      = "COMPARISON_GT"
      threshold_value = 300
      duration        = "300s"
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MAX"
      }
    }
  }

  notification_channels = var.notification_channels
  documentation {
    mime_type = "text/markdown"
    content   = "The recovery point objective is at risk. See ${local.runbook}/phase-6-disaster-recovery/README.md, section Replica lag."
  }
}
