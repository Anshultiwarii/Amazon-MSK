# GCP Cloud SQL Public IP Hard-Mandate Policy
# Banking Hard-Mandate: No Cloud SQL instance with Public IP enabled

package terraform.gcp.cloudsql

import future.keywords.if
import future.keywords.in

# Policy metadata
policy_id := "SEC-GCP-SQL-001"
policy_name := "Cloud SQL Instance Must Not Have Public IP Enabled"
policy_version := "1.0.0"
severity := "CRITICAL"
blocking := true

# Deny if Cloud SQL instance has public IP enabled
deny[msg] {
    resource := input.resource
    resource.type == "google_sql_database_instance"
    
    # Check if public IP is enabled
    has_public_ip_enabled(resource)
    
    msg := {
        "policy_id": policy_id,
        "policy_name": policy_name,
        "policy_version": policy_version,
        "severity": severity,
        "blocking": blocking,
        "message": sprintf("Cloud SQL instance '%s' has public IP enabled. This violates mandatory security policy.", [resource.address]),
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "settings.ip_configuration.ipv4_enabled",
        "current_value": get_public_ip_value(resource),
        "required_value": false,
        "remediation": "Set 'settings.ip_configuration.ipv4_enabled = false' in the google_sql_database_instance resource. Use private IP and Cloud SQL Proxy for secure access."
    }
}

# Helper function to check if public IP is enabled
has_public_ip_enabled(resource) if {
    resource.values.settings[_].ip_configuration[_].ipv4_enabled == true
}

has_public_ip_enabled(resource) if {
    resource.planned_values.settings[_].ip_configuration[_].ipv4_enabled == true
}

# Check for default behavior (public IP enabled if not explicitly disabled)
has_public_ip_enabled(resource) if {
    not resource.values.settings[_].ip_configuration
    input.environment == "PROD"
}

# Helper function to get current public IP value
get_public_ip_value(resource) := value {
    value := resource.values.settings[_].ip_configuration[_].ipv4_enabled
} else := value {
    value := resource.planned_values.settings[_].ip_configuration[_].ipv4_enabled
} else := "not_configured"
